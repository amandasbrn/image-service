# Fresh installation validation

**Validated:** 9 December 2026 (Australia/Sydney)

This was a separate checkout on the same laptop. It was not a clean-machine
test. The fresh checkout passed all 24 automated tests and a live four-image
workflow.

## What was protected

- The original Java, Streamlit and Milvus processes were stopped before testing.
- The test used a new temporary checkout and a new Python virtual environment.
- No original images, manifest, database, virtual environment or private config
  were copied into the test checkout.
- The original dataset and benchmark CSVs were not edited or re-evaluated.
- The original local dataset had 105 manifest associations before the test. All
  hashes matched their files.

The test checkout used the repository commit available at the time plus the
reviewed documentation and screenshot files that had not yet been committed.
Those files were copied only for validation. They were not committed or pushed.

## Environment

| Item | Tested value |
|---|---|
| OS | macOS 26.6.2, Apple Silicon arm64 |
| Java used | Oracle JDK 27.0.1.1 |
| Maven | Wrapper 3.10.2 |
| Python | 3.11.15 |
| Python environment | New `python/.venv` |
| pip | 24.0 |
| JDK 21 | Project target; not independently tested |

Development and testing used JDK 27 because it was installed on the machine.
JDK 21 remains the Maven target but was not validated. Windows and Linux were
not tested.

## Installation commands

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

All seven direct dependencies installed successfully. `pip check` found no
broken requirements. No requirements or system-wide libraries changed.

The sandbox initially blocked GitHub/PyPI DNS and local port binding. The same
commands passed after approved access. These were environment restrictions, not
application failures.

## Automated tests

| Suite | Passed | Failed/errors/skipped |
|---|---:|---:|
| Maven Java tests | 7 | 0 / 0 / 0 |
| Dataset and evaluation tests | 11 | 0 / 0 / 0 |
| Python search-service tests | 6 | 0 / 0 / 0 |
| **Total** | **24** | **0 / 0 / 0** |

The tests use mocked or loopback HTTP responses, temporary files, synthetic
embeddings and an isolated temporary Milvus database. They do not prove
exhaustive correctness. See the [testing guide](testing.md) for every test case.

## Live end-to-end check

The check followed the README's manual Streamlit workflow:

1. Started Java with `./mvnw spring-boot:run`.
2. Confirmed `/status` returned `Image service is running`.
3. Opened Streamlit on port 8501.
4. Used **Download & Index** for `Elephant` with limit 2, then `Bicycle` with
   limit 2. Each request downloaded 2 images, reused 0 and failed 0. Each added
   2 embeddings.
5. Searched in the browser for an elephant and a bicycle. Ranked images and
   cosine scores appeared.
6. Stopped Streamlit and ran `python search-service/index_images.py` again.
   It found 4 existing hashes, skipped 4 and inserted 0 new embeddings.
7. Ran `python scripts/dataset_summary.py --include-indexed`. It reported 2
   classes, 4 files, 4 hashes, 4 embeddings, 0 duplicates and 0 missing files.
8. Restarted Streamlit. Search results persisted.
9. Stopped Java and Streamlit. Ports 8080 and 8501 were free, and Milvus had no
   remaining lock owner.

Only four images were downloaded. No HTTP 504 or other live Openverse error
occurred during these two requests. The sample was not used for the historical
evaluation.

## Warnings

- Mockito printed a dynamic-agent and class-sharing warning on the newer JDK.
  Java tests still passed.
- Milvus printed its `mvccTs` timestamp warning. Counts, deduplication and
  persistence checks passed.
- Ctrl+C printed a worker `KeyboardInterrupt` traceback. The lock was released
  and the database reopened, so no application change was needed.
- Streamlit suggested the optional Watchdog package. It was not installed.
- pip reported an available upgrade and a cache permission warning. Installation
  still succeeded.

## Reproducibility limits

- The test reused the laptop's global Java and Python runtimes.
- Maven reused its wrapper and dependency cache.
- pip reused cached wheels and downloaded some transitive packages.
- CLIP reused the existing Hugging Face model cache.
- The OS trust store, certificates, network settings and other laptop state were
  reused. HTTPS verification was not weakened.
- Openverse can return different images or fail later. Four successful downloads
  do not reproduce the historical 100-image benchmark.
- The temporary checkout is not a deployment artifact. Both original and test
  services are stopped.
