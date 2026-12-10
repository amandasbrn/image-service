# Fresh installation validation

Validated on 9 December 2026 (Australia/Sydney). A fresh GitHub checkout and a
new Python environment passed all 24 tests and a live four-image workflow.
This was a same-laptop test, not a clean-machine test.

## Checkout and protection of existing data

The isolated checkout was created in a new `mktemp -d` directory named
`image-service-fresh-test.jAMSPX`. The repository is in its `project/` child.
The directory remains available in system temporary storage.

The remote and original checkout both resolved to commit
`10600088fe98e36710fe5f0827043e1fe4cbffc3`.
The current uncommitted README, error analysis, six screenshots, manual
judgement CSV and Penguin diagnostic CSV were copied over the clone. They were
not committed or pushed. The reviewed submission must include these files;
cloning the published commit alone does not include them. The unlinked `.mov`
was not copied. Final README corrections and this report came after the runtime test.

No downloaded images, manifest, Milvus database, virtual environment, `.local`
trust configuration or private environment files were copied. The clone tracked
none of these generated files. Existing benchmark CSVs stayed unchanged.
The original Java service was stopped with SIGTERM to free port 8080. Streamlit
was already stopped. All live requests used the fresh service in the isolated checkout.

A read-only check found **105 current original manifest associations**, all with
matching hashes. The manifest timestamp was 19:38:29, before this test began.
The historical benchmark remains 100 images; current local data has changed
since then. This test did not edit or index the original image, manifest or
database. Original screenshots and evaluation results stayed intact.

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

All seven pinned direct dependencies installed: torch 2.15.0,
transformers 5.26.0, pymilvus 3.0.4, milvus-lite 3.2.2, pillow 13.0.0,
streamlit 1.68.0 and requests 2.34.2. `pip check` reported no broken requirements.
The README's unnecessary pip upgrade was omitted and removed from the instructions.
Transitive dependencies are not fully pinned. This install downloaded newer
packages such as filelock 4.4.1 and regex 2026.12.8. No requirements or system
libraries changed.

The sandbox initially blocked GitHub/PyPI DNS and local port binding. The same
commands succeeded with approved access. These were environment restrictions,
not package or application failures.

## Automated tests

| Suite | Tests | Failures/errors/skips |
|---|---:|---|
| Maven Java tests | 7 | 0 / 0 / 0 |
| Dataset and evaluation tests | 11 | 0 / 0 / 0 |
| Python search-service tests | 6 | 0 / 0 / 0 |
| Total | **24** | **0 / 0 / 0** |

The Java suite uses mocked or loopback responses. Python metric tests use
synthetic examples. Index tests use temporary files and synthetic embeddings.
The Milvus worker test uses a temporary database and checks insertion, search,
duplicate handling, reopening and shutdown. These tests support the live run;
they do not prove exhaustive correctness.

## Live end-to-end check

The live check followed the README's manual Streamlit workflow:

1. Started `./mvnw spring-boot:run` in terminal A.
2. `curl http://localhost:8080/status` returned `Image service is running`.
3. Ran `python search-service/index_images.py` before Streamlit to create an
   empty collection: discovered 0, inserted 0, failed 0.
4. Started `python -m streamlit run search-service/app.py --server.headless true`
   in terminal B and opened the actual browser UI on port 8501.
5. Submitted **Elephant, limit 2**, then **Bicycle, limit 2** through Download &
   Index. Each reported 2 downloaded, 0 reused and 0 failed. Each inserted 2
   embeddings. The second action skipped the first class's 2 existing images.
6. Searched for `An animal with a long trunk` and `A vehicle powered by pedalling`.
   The browser showed ranked images and cosine scores. The first elephant result
   was checked visually.
7. Stopped Streamlit with Ctrl+C, checked the lock was released, then ran
   `python search-service/index_images.py`: discovered 4, existing hashes 4,
   skipped 4, inserted **0**, failed 0, removed stale 0.
8. Ran `python scripts/dataset_summary.py --include-indexed`: 2 classes,
   4 associations, 4 files, 4 unique content hashes, 4 indexed embeddings,
   0 duplicate embeddings, 0 missing files and 0 untracked images.
9. Restarted Streamlit, reloaded the browser, and repeated the bicycle query.
   Its scores stayed 0.2924, 0.2564 and 0.1751. No recollection or indexing was needed.
10. Stopped Streamlit and Java with Ctrl+C. Both parent processes exited with
    status 0, Java reported graceful shutdown complete, ports 8080/8501 had no
    listeners, and the fresh Milvus LOCK had no open owner.

The long-trunk query displayed scores 0.2926, 0.2863 and 0.2280. These are
sample observations, not benchmark metrics. No full evaluation ran, so the
original CSVs stayed unchanged. Only four images were downloaded. Neither
request returned HTTP 504 or another live Openverse error.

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
- Terminal Ctrl+C also reached the worker and printed a `KeyboardInterrupt`
  traceback. Shutdown released the database lock and reopening succeeded. No
  application change was made to hide the warning.
- Streamlit suggested the optional Watchdog package; it was not installed.
- pip advertised an upgrade, and sandboxed checks warned that the user pip
  cache was not writable. Approved installation succeeded using the cache.

README corrections select Python 3.11 and use `python` after activation. They
also clarify collection counts, the two-class check, tested OS/JDK, Ctrl+C
warning, and the fact that fresh Openverse images and scores can differ.

## Reproducibility limits

- Global Java and Python installations were reused. No OS or runtime installation
  was tested. JDK 21, Windows and Linux remain untested.
- Maven reused its wrapper distribution and `.m2` cache. A fully uncached Maven
  bootstrap was not tested.
- pip reused cached wheels and fetched some transitive dependencies. The virtual
  environment was new.
- CLIP reused the Hugging Face model cache. A first-time download on a clean
  machine was not tested. No offline-mode override was set.
- No Java trust, Python certificate, Hugging Face or pip-index overrides were
  present in the inspected shell. No user Maven, pip or Streamlit config files
  were found at the checked paths. The JDK trust store, OS certificates, network
  settings and other laptop state were reused and not fully audited. HTTPS
  verification stayed enabled.
- Openverse can return different images or fail later. Four successful downloads
  do not prove service availability or reproduce the historical benchmark.
- The isolated checkout remains temporary. It is not a deployment or committed
  artifact. Both original and test services are stopped.
