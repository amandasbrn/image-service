# Image Retrieval

## Semantic search

Install the Python dependencies from the project virtual environment:

```bash
python -m pip install -r search-service/requirements.txt
```

Index new images (existing SHA-256 hashes are skipped):

```bash
python search-service/index_images.py
```

Start the search UI:

```bash
python -m streamlit run search-service/app.py
```

On macOS, CLIP/PyTorch runs in the main process and Milvus Lite/FAISS runs in
a reusable independent subprocess. This avoids loading their different OpenMP
runtimes into one process. Do not set `KMP_DUPLICATE_LIB_OK`.

Milvus Lite allows only one process to own a local database, so stop Streamlit
before running the indexing script.

## Java TLS trust on macOS

The Maven project targets Java 21. Install a JDK 21 distribution, then select it
explicitly so Maven and Spring Boot use the same runtime. Oracle JDK 27 was the
only modern JDK installed during diagnosis and also passed the build and TLS
tests, but JDK 21 matches the version declared in `pom.xml`:

```bash
export JAVA_HOME="$(/usr/libexec/java_home -v 21)"
./mvnw -version
./mvnw spring-boot:run
```

Openverse normally presents a public certificate for `openverse.org` issued by
Google Trust Services. The standard JDK truststore validates that chain without
any application-specific SSL configuration. Check the active network with:

```bash
curl -v 'https://api.openverse.org/v1/images/?q=dog&page_size=1' -o /dev/null
openssl s_client -connect api.openverse.org:443 \
  -servername api.openverse.org </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -fingerprint -sha256
```

If the issuer is a local firewall such as Fortinet instead of Google Trust
Services, TLS inspection is active. Prefer asking the network administrator to
exempt `api.openverse.org`, correcting the VPN/firewall configuration, or using
a network that supplies the public chain.

If organizational policy requires TLS inspection, obtain the organization's CA
certificate and SHA-256 fingerprint from the network administrator through a
separate trusted channel. Do not export or trust the intercepted website leaf.
After verifying the fingerprint, create a project-local truststore that retains
the JDK's public roots and adds only that administrator-provided CA:

```bash
mkdir -p .local
cp "$JAVA_HOME/lib/security/cacerts" .local/java-cacerts.p12
openssl x509 -in /path/to/verified-company-ca.pem \
  -noout -subject -issuer -fingerprint -sha256
keytool -importcert -noprompt -trustcacerts \
  -alias company-tls-inspection-ca \
  -file /path/to/verified-company-ca.pem \
  -keystore .local/java-cacerts.p12 \
  -storepass changeit
JAVA_TOOL_OPTIONS="-Djavax.net.ssl.trustStore=$PWD/.local/java-cacerts.p12 \
  -Djavax.net.ssl.trustStorePassword=changeit" \
  ./mvnw spring-boot:run
```

The `.local/` directory is ignored by Git so private organization trust
configuration cannot be committed accidentally. Certificate and hostname
verification remain enabled in both configurations.
