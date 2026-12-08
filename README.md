# Image Retrieval

## Dataset collection

Start (or restart) the Java service so it is running the current code:

```bash
./mvnw spring-boot:run
```

The download API is `POST /images/download?query=Golden%20retriever&limit=3`.
It returns JSON with `requestedClass`, `requestedCount`, `resultsFound`,
`downloaded`, `failed`, `existing`, `associationsAdded`, and
`associationsAlreadyPresent`. Empty queries and limits outside 1–20 return
HTTP 400. An unavailable or invalid Openverse search response returns HTTP 502.
Downloaded bodies must decode as images before they are saved or recorded.
HTTPS certificate and hostname verification remain enabled.

```bash
curl -X POST 'http://localhost:8080/images/download?query=Golden%20retriever&limit=3'
```

In another terminal, preview the 20-class plan. Start with 3 results per class;
if they collect reliably, rerun with 5. The second run resumes from the
manifest and skips classes already at the target:

```bash
python/.venv/bin/python scripts/collect_dataset.py --limit 3 --dry-run
python/.venv/bin/python scripts/collect_dataset.py --limit 3
python/.venv/bin/python scripts/collect_dataset.py --limit 5
```

The script requests up to the target number of Openverse results for each of
these classes, in order:

1. Elephant
2. Golden retriever
3. Cat
4. Penguin
5. Butterfly
6. Sports car
7. Bicycle
8. Airplane
9. Train
10. Snowy mountain
11. Waterfall
12. Beach
13. Desert
14. Pizza
15. Sushi
16. Strawberry
17. Coffee cup
18. Chair
19. Laptop
20. Guitar

Collection is sequential. The script waits two seconds between actual requests;
Java retains its timeout and retry/backoff behavior for Openverse, including
429 and 504 responses. One failed class does not stop the others. Repeating a
run skips complete classes and retries incomplete ones while keeping existing
images and manifest entries. To retry only selected classes, or set a different
target for one class:

```bash
python/.venv/bin/python scripts/collect_dataset.py --limit 3 \
  --class-name "Golden retriever" \
  --class-name "Sports car"
python/.venv/bin/python scripts/collect_dataset.py --limit 3 \
  --class-name "Golden retriever" \
  --class-limit "Golden retriever=5"
```

The final report labels each selected class successful, incomplete or failed
using existing manifest-backed files. An incomplete run exits with status 1;
rerun the same command later. The target is a request page size, so a class
can remain incomplete if Openverse returns too few usable results. Review the
printed per-class counts rather than assuming the requested count was saved.

Successful downloads are recorded in `downloads/manifest.csv`. The CSV has the
Openverse ID, path relative to `downloads/`, requested class, title, tags,
creator, license, source URL and SHA-256 content hash. A row represents a
successful **class association**, not necessarily a unique image. The same
Openverse image can legitimately have rows for different requested classes,
but the same `(Openverse ID, requested class)` association is written only
once. Existing non-empty image files are reused rather than overwritten.

`downloads/` and Milvus `*.db` data remain excluded from Git.

### Metadata boundary

The manifest is used only for documentation and assessment. Requested classes
and Openverse metadata are weak reference labels; they are not guaranteed
ground truth.

Metadata, class names and filenames are never passed to the CLIP image
encoder. `search-service/index_images.py` opens each image and passes only its
RGB pixels to `encode_images`. Milvus stores the resulting embedding plus the
relative path and SHA-256 hash. Search ranking still uses only CLIP embeddings
and cosine similarity.

### Dataset and index summary

The safe summary (no Milvus connection) can run at any time:

```bash
python3 scripts/dataset_summary.py
```

For the actual indexed record count, first stop Streamlit, then run:

```bash
python/.venv/bin/python scripts/dataset_summary.py --include-indexed
```

The indexed summary deliberately uses the existing isolated Milvus worker.
Never run it while Streamlit owns the database. It reports class associations,
unique files, content hashes, multiple-class associations, duplicate manifest
rows, duplicate-content files, missing/untracked files, indexed records and
duplicate embeddings where measurable. Per-request download failures are
reported by `collect_dataset.py`; failed downloads are not added to the success
manifest.

## Indexing and semantic search

Create the project virtual environment once and install its dependencies:

```bash
python3 -m venv python/.venv
python/.venv/bin/python -m pip install -r search-service/requirements.txt
```

Index new images (existing SHA-256 hashes are skipped):

```bash
python/.venv/bin/python search-service/index_images.py
```

The indexer reports discovered, skipped, failed, inserted and removed-stale
counts. It skips unreadable images individually. It removes an old embedding
when its relative path is missing or its file hash has changed, then indexes
the new pixels if valid. Run indexing after editing image files so search does
not retain results for the old contents. The manifest records the original
successful download; it is not an edit log for later manual file changes.

The first indexing run creates `search-service/images.db` and its empty
collection if needed. Streamlit also creates the collection on first start.

Start the search UI:

```bash
python/.venv/bin/python -m streamlit run search-service/app.py
```

On macOS, CLIP/PyTorch runs in the main process and Milvus Lite/FAISS runs in
a reusable independent subprocess. This avoids loading their different OpenMP
runtimes into one process. Do not set `KMP_DUPLICATE_LIB_OK`.

Milvus Lite allows only one process to own a local database. For this local,
single-user project, stop Streamlit before running the standalone indexer or
indexed summary. There is no multi-writer coordination. Index metadata is read
in batches with Milvus's query iterator, so hash checks are not capped at the
first 1,000 records.

Maintenance-only experiments are under `scripts/maintenance/`. Each script
requires an explicit confirmation flag. They are not
part of normal collection, indexing or test commands.

## Validation

Run the automated checks with:

```bash
./mvnw test
python3 -m unittest discover -s scripts -p 'test_*.py' -v
python/.venv/bin/python -m unittest discover \
  -s search-service -p 'test_*.py' -v
```

The Java tests use a loopback mock API and temporary images. The Python tests
use temporary images and an isolated temporary Milvus database. They cover
manifest idempotence, collection reporting, query encoding, partial download
failures, invalid image bodies, unreadable image handling, stale record removal,
incremental SHA-256 deduplication, fresh database creation and synthetic-vector
search. These are mocked/local tests, not live Openverse validation.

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
