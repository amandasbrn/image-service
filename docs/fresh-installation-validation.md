# Fresh installation validation

Validated on 9 December 2026 (Australia/Sydney). A fresh GitHub checkout with
a new Python environment passed all 24 tests and a live four-image workflow.
This was a fresh project installation on the same laptop, not a clean-machine test.

## Checkout and protection of existing data

The isolated checkout was created under a new `mktemp -d` directory named
`image-service-fresh-test.jAMSPX`, with the repository in its `project/` child.
It remains available for inspection in the system temporary directory.

The remote and original checkout both resolved to commit
`10600088fe98e36710fe5f0827043e1fe4cbffc3`.
The current uncommitted README, error-analysis document, six screenshot PNGs,
manual judgment CSV and Penguin diagnostic CSV were explicitly copied over the
clone. They were not committed or pushed. These files must be included in the
eventual reviewed submission; cloning the current published commit alone does
not include that overlay. The unlinked local demonstration `.mov` was not copied.
The final README corrections and this report were added after the runtime test.

No downloaded images, manifest, Milvus database, virtual environment, `.local`
trust configuration or private environment files were copied from the original.
The clone's tracked-file inventory contained none of these generated files.
Existing benchmark CSVs are tracked documentation and were retained unchanged.
The original Java service was stopped with SIGTERM to free port 8080; original
Streamlit was already stopped. All live collection requests targeted the fresh
service running from the isolated checkout.

A read-only check found **105 current original manifest associations**, all with
matching image hashes. Its modification time was 19:38:29, before this validation
started. The historical benchmark remains 100 images; the current local data
has changed since that benchmark. No original image, manifest or database was
edited or opened for indexing during this test. Original screenshots and
evaluation results were preserved.

## Environment and installation

| Item | Observed value |
|---|---|
| OS | macOS 26.6.2, build 25G83, Apple Silicon arm64 |
| Java used | Oracle JDK 27.0.1.1, globally installed |
| JDK 21 | Unavailable; not tested. Maven compiled with release target 21. |
| Python | Globally installed Python 3.11.15 |
| Python environment | New `python/.venv`, no inherited site packages |
| pip | 24.0; no upgrade performed |
| Maven Wrapper | Maven 3.10.2; `./mvnw --version` and `./mvnw test` succeeded |

Commands executed from the isolated checkout (after cloning and the explicit
documentation overlay):

```bash
python3.11 -m venv python/.venv
source python/.venv/bin/activate
python -m pip install -r search-service/requirements.txt
python -m pip check
./mvnw --version
./mvnw test
python -m unittest discover -s scripts -p 'test_*.py' -v
python -m unittest discover -s search-service -p 'test_*.py' -v
```

All seven pinned direct dependencies installed successfully: torch 2.15.0,
transformers 5.26.0, pymilvus 3.0.4, milvus-lite 3.2.2, pillow 13.0.0,
streamlit 1.68.0 and requests 2.34.2. `pip check` reported no broken requirements.
The README's unnecessary pip upgrade was omitted and removed from the instructions.
Transitive dependencies are not fully pinned: this install downloaded newer
available packages such as filelock 4.4.1 and regex 2026.12.8. No requirements
were changed and no system-wide library upgrade was performed.

The sandbox initially blocked GitHub/PyPI DNS access. The same commands succeeded
with approved network access. Local server operations also required permission
to bind ports. These were execution-environment restrictions, not package or
application failures.

## Automated tests

| Suite | Tests | Failures/errors/skips |
|---|---:|---|
| Maven Java tests | 7 | 0 / 0 / 0 |
| Dataset and evaluation tests | 11 | 0 / 0 / 0 |
| Python search-service tests | 6 | 0 / 0 / 0 |
| Total | **24** | **0 / 0 / 0** |

The Java suite uses mocked/loopback responses. Python metric tests use synthetic
examples; index tests use temporary image files and synthetic embeddings. The
Milvus worker test uses an isolated temporary database and checks insertion,
search, duplicate handling, reopening and shutdown. These tests complement the
live run below; they do not establish exhaustive correctness.

## Live end-to-end check

Executed in this order, using the README's manual Streamlit collection option:

1. Started `./mvnw spring-boot:run` in terminal A.
2. `curl http://localhost:8080/status` returned `Image service is running`.
3. Ran `python search-service/index_images.py` before Streamlit to create an
   empty collection: discovered 0, inserted 0, failed 0.
4. Started `python -m streamlit run search-service/app.py --server.headless true`
   in terminal B and opened the actual browser UI on port 8501.
5. Submitted **Elephant, limit 2**, then **Bicycle, limit 2** through Download &
   Index. Each reported 2 downloaded, 0 reused and 0 failed. Each inserted 2
   embeddings; the second action skipped the first class's 2 existing images.
6. Searched for `An animal with a long trunk` and `A vehicle powered by pedalling`
   in the browser. Ranked images and cosine scores were displayed. The first
   elephant result was visually checked in the browser.
7. Stopped Streamlit with Ctrl+C, checked the lock was released, then ran
   `python search-service/index_images.py`: discovered 4, existing hashes 4,
   skipped 4, inserted **0**, failed 0, removed stale 0.
8. Ran `python scripts/dataset_summary.py --include-indexed`: 2 classes,
   4 associations, 4 files, 4 unique content hashes, 4 indexed embeddings,
   0 duplicate embeddings, 0 missing files and 0 untracked images.
9. Restarted Streamlit, reloaded the browser, and repeated the bicycle query.
   Its three displayed scores were unchanged: 0.2924, 0.2564, 0.1751. No
   recollection or indexing was needed after restart.
10. Stopped Streamlit and Java with Ctrl+C. Both parent processes exited with
    status 0, Java reported graceful shutdown complete, ports 8080/8501 had no
    listeners, and the fresh Milvus LOCK had no open owner.

The long-trunk query displayed scores 0.2926, 0.2863 and 0.2280. These are sample
observations, not new benchmark metrics. No full evaluation was run, preserving
the original CSVs. Only four images were downloaded; no HTTP 504 or other live
Openverse failure occurred in these two requests.

The four fresh manifest paths were:

- `0e4f4b12-3806-465e-ae91-c76572ac3560.jpg` — Elephant
- `146f30d7-823b-40b4-ba51-0724599a01e8.jpg` — Elephant
- `e58c9c13-572f-4288-baf8-4aa3331a3130.jpg` — Bicycle
- `25ee41ea-8f6d-4aaf-bbc4-225cd02d0271.jpg` — Bicycle

## Warnings and README corrections

- Mockito warned about dynamic agent attachment on the newer JDK; Java tests
  passed. A JVM class-sharing warning accompanied the agent attachment.
- Milvus printed its `mvccTs` fallback warning. Row counts, deduplication and
  persistence checks passed; this is not a general integrity guarantee.
- Terminal Ctrl+C also reached the worker, producing a `KeyboardInterrupt`
  traceback. Shutdown released the database lock and reopening succeeded, but
  the shutdown log was not clean. No application change was made to suppress it.
- Streamlit suggested the optional Watchdog package; it was not installed.
- pip advertised an upgrade, and sandboxed checks warned that the user pip
  cache was not writable. Approved installation succeeded using the cache.

README corrections explicitly select Python 3.11 when creating the environment,
use `python` after activation for both Python test suites, omit the pip upgrade,
clarify that the final collection command requests five images while the summary
only reports counts, provide a small two-class collection command, state the
tested OS/JDK, describe the Ctrl+C warning, and explain that fresh Openverse
images and scores can differ from the saved benchmark.

## Reproducibility limits

- Global Java and Python installations were reused; no OS or runtime installation
  was tested. JDK 21, Windows and Linux remain untested.
- Maven used its existing wrapper distribution and dependency cache under `.m2`.
  This did not test a completely uncached Maven bootstrap.
- pip reused cached wheels and fetched some transitive dependencies. The virtual
  environment itself was newly created.
- CLIP reused the existing Hugging Face model cache. First-time model download
  on a clean machine was not tested. No offline-mode override was set.
- No Java trust overrides, Python certificate overrides, Hugging Face overrides
  or pip index override variables were present in the inspected shell. No user
  Maven settings, pip configuration or Streamlit config files were found at the
  standard paths checked. The installed JDK trust store, OS certificates, network
  configuration and other laptop state were still reused and not exhaustively
  audited. HTTPS verification was not weakened.
- Openverse can return different images or fail later. Four successful downloads
  do not establish service availability or reproduce the historical benchmark.
- The isolated checkout remains in temporary storage; it is not a deployment or
  a committed artifact. Both original and test services are left stopped.
