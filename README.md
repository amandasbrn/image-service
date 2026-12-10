# Semantic Image Search

A local semantic image search application built for the Bank MAS Machine
Learning Engineer take-home assessment. A user can search with natural language,
such as “an animal with a long trunk”, and see the most similar images ranked by
a pretrained CLIP model and Milvus Lite.

The project also includes Openverse collection through the Java endpoint, CSV
metadata tracking, an optional sequential collection script, incremental
indexing, dataset validation, retrieval evaluation and automated tests. It does
not train or fine-tune a model.

## Demonstration

The Streamlit application supports:

- natural-language image search with configurable Top-K results;
- ranked images with cosine similarity scores;
- manual Openverse download and indexing from the sidebar; and
- visible warnings and errors for invalid input, failed services and missing
  local files.

The six real application screenshots below show search, collection, mixed
results, input validation and a semantic limitation. Screenshot 03 records the
later addition of five city-lights images; screenshots are demonstration evidence,
not a new benchmark. See the [capture guide](docs/screenshots/README.md).

![Semantic image search overview](docs/screenshots/01-search-overview.png)

![Natural-language search results](docs/screenshots/02-natural-language-search.png)

![Download and index workflow](docs/screenshots/03-download-and-index.png)

![Mixed-category semantic results](docs/screenshots/04-mixed-category-search.png)

![Handled application error](docs/screenshots/05-error-handling.png)

![Example semantic-search limitation](docs/screenshots/06-semantic-limitation.png)

## Key results

### Historical 100-image benchmark dataset and index

All evaluation and performance figures below refer to the saved original
100-image benchmark. They are not measurements of the expanded current dataset.

| Measure | Result |
|---|---:|
| Collection classes | 20 |
| Images per class | 5 |
| Successful class associations | 100 |
| Unique image files | 100 |
| Unique SHA-256 content hashes | 100 |
| Milvus embeddings | 100 |
| Duplicate embeddings | 0 |
| Missing files | 0 |
| Hash mismatches | 0 |
| Untracked images | 0 |

### Retrieval quality

| Evaluation | Result |
|---|---:|
| Mean Precision@1 | **100.0%** |
| Mean Precision@3 | **96.7%** |
| Mean Precision@5 | **91.0%** |
| Mean Recall@5 | **91.0%** |
| Classes with perfect Precision@5 | **14 / 20** |
| Manually judged descriptive-query relevance | **28 / 30** |
| Manual descriptive-query mean Precision@3 | **93.3%** |

The class metrics use manifest class associations as weak reference labels. The
descriptive-query result is a separate manual judgement, not an automatic label
produced by the evaluator.

### Local performance

| Measure | Result |
|---|---:|
| CLIP model initialization | 1.678 s |
| Milvus initialization | 0.482 s |
| Mean text encoding | 6.371 ms |
| Mean vector retrieval | 1.393 ms |
| Mean warm search latency | 7.764 ms |
| Median warm search latency | 7.353 ms |

These measurements cover the local Python retrieval pipeline on 100 indexed
images. They do not include browser rendering, Streamlit UI work, image
downloading or production network latency.

## System architecture

```mermaid
flowchart TB
    UI["Streamlit user interface"]

    subgraph COLLECTION["1. Image Collection"]
        direction LR
        AUTO["Optional automated collection script<br/>scripts/collect_dataset.py"]
        JAVA["Java Spring Boot<br/>POST /images/download"]
        OPENVERSE["Openverse API"]
        IMAGES[("Local image storage<br/>downloads/")]
        MANIFEST["Separate CSV manifest<br/>metadata and class associations"]
    end

    subgraph INGESTION["2. Image Ingestion"]
        direction LR
        INDEXER["Incremental Python indexer"]
        DEDUP["Decode image pixels<br/>SHA-256 exact deduplication"]
        IMAGE_CLIP["CLIP image encoder<br/>pixels only"]
    end

    subgraph RETRIEVAL["3. Semantic Retrieval"]
        direction LR
        TEXT_CLIP["CLIP text encoder"]
        WORKER["Independent Milvus<br/>worker subprocess"]
        MILVUS[("Milvus Lite vector database<br/>cosine Top-K search")]
        RANKED["Ranked image paths<br/>and cosine scores"]
    end

    subgraph EVALUATION["4. Offline Evaluation"]
        direction LR
        EVAL["Evaluation script<br/>scripts/evaluate_search.py"]
        EVALCSV["Evaluation and timing CSVs"]
    end

    AUTO -.->|class query and limit| JAVA
    UI -->|Primary benchmark workflow:<br/>Download & Index| JAVA
    JAVA -->|search query| OPENVERSE
    OPENVERSE -->|metadata and image URLs| JAVA
    JAVA -->|successfully downloaded files| IMAGES
    JAVA -->|download metadata| MANIFEST
    JAVA -->|download complete| UI

    UI -->|then triggers indexing| INDEXER
    IMAGES --> INDEXER
    INDEXER --> DEDUP
    DEDUP --> IMAGE_CLIP
    IMAGE_CLIP -->|512-D image embeddings, paths and hashes| WORKER

    UI -->|natural-language query| TEXT_CLIP
    TEXT_CLIP -->|512-D query embedding| WORKER
    WORKER -->|store embeddings or search vectors| MILVUS
    MILVUS -->|cosine Top-K matches| WORKER
    WORKER --> RANKED
    RANKED --> UI
    IMAGES -->|Read image files for display| UI

    EVAL -->|evaluation queries| TEXT_CLIP
    WORKER -->|retrieved results| EVAL
    MANIFEST -.->|weak reference labels<br/>applied after retrieval| EVAL
    EVAL --> EVALCSV
```

Collection and indexing create the searchable image representation. Search uses
only image pixels, text queries and vector similarity. Openverse titles, tags,
creator details, licences, filenames and requested class names never generate
embeddings or change ranking.

## Technology stack

| Area | Technology | Role |
|---|---|---|
| Image API | Java 21, Spring Boot 4.2 | Openverse requests, validation, retries and downloads |
| Collection client | Python 3.11, Requests | Optional sequential 20-class collection script |
| ML model | `openai/clip-vit-base-patch32` | Shared image and text embedding space |
| Image handling | Pillow | Decode images and convert pixels to RGB |
| Vector search | Milvus Lite, PyMilvus | Local embedding storage and cosine Top-K search |
| User interface | Streamlit | Search, ranked display and manual download/index flow |
| Metadata | CSV | Lightweight provenance and weak evaluation labels |
| Tests | JUnit, Spring test tools, `unittest` | Java, data, evaluation and search checks |

## Setup from a fresh machine

### Prerequisites

- Git
- JDK 21 (the Maven project targets Java 21)
- Python 3.11
- Internet access for Openverse, Python packages and the first CLIP model load

The current repository was verified with Python 3.11.15. Tests also pass on the
installed Oracle JDK 27.0.1.1. JDK 21 is the target declared in `pom.xml`, but
was unavailable for the fresh-installation test and has not been runtime-tested.
The fresh checkout was tested on macOS 26.6.2 (Apple Silicon); Windows and Linux
were not tested. See [fresh-installation validation](docs/fresh-installation-validation.md)
for the results and reused machine caches.

### 1. Clone and install

```bash
git clone https://github.com/amandasbrn/image-service.git
cd image-service

java -version
python3.11 --version

python3.11 -m venv python/.venv
source python/.venv/bin/activate
python -m pip install -r search-service/requirements.txt
```

On Windows, activate with `python\.venv\Scripts\activate` and use `mvnw.cmd`
instead of `./mvnw`.

### 2. Start the Java service

In terminal A:

```bash
./mvnw spring-boot:run
```

Check it:

```bash
curl http://localhost:8080/status
```

The main collection endpoint is:

```text
POST /images/download?query=Golden%20retriever&limit=5
```

It returns structured counts for results found, downloaded, reused, failed and
manifest associations.

There are two collection workflows. The optional automated script runs classes
sequentially and its core logic is covered by tests. During live collection,
repeated HTTP 500 responses prevented it from completing the benchmark reliably.
The historical 100-image benchmark was collected by manually triggering the
same **Download & Index** workflow in Streamlit. This allowed individual class
requests to be controlled and retried when needed. Both workflows call the same
Java REST endpoint and populate the same CSV manifest after successful downloads.
The HTTP 500 responses are observed upstream request failures; their root cause
was not confirmed, and they are not attributed to the collection script.

### 3. Recommended: collect and index with Streamlit

In terminal B, keep Java running and activate the virtual environment:

```bash
source python/.venv/bin/activate
python -m streamlit run search-service/app.py
```

Open the local URL printed by Streamlit, normally `http://localhost:8501`. The
first run may download the pretrained CLIP model. In the sidebar, enter a class
name, choose the number of images, and click **Download & Index**. Each click
calls the Java endpoint, saves successful downloads and immediately indexes new
images. Repeat the form for each class. This is the recommended method and was
the method used for the historical 100-image benchmark; individual classes can
be controlled and retried as needed.

For a small installation check, use the same sidebar workflow: enter `Elephant`
with `2` images and click **Download & Index**, then repeat with `Bicycle` and
`2` images. This matches the validated fresh-project check. Openverse results
and image availability can change, so a fresh collection can produce different
images and evaluation scores. The published benchmark describes the saved
evaluation run, not every future dataset.

When using **Download & Index**, standalone indexing is unnecessary. Do not run
`python search-service/index_images.py` at the same time as Streamlit.

### 4. Optional automated collection script

The sequential script is useful when you want a repeatable command-line plan,
but it only downloads through the Java endpoint; it does not index images. Keep
Java running and run it from another terminal with the virtual environment
active:

```bash
source python/.venv/bin/activate
python scripts/collect_dataset.py --limit 5 --dry-run
python scripts/collect_dataset.py --limit 5
python scripts/dataset_summary.py
```

The script resumes classes that already have manifest-backed files and reports
incomplete or failed classes. It was implemented and its core logic was tested,
but repeated HTTP 500 responses prevented reliable completion of the historical
benchmark through this path. Those are observed upstream request failures with
an unconfirmed cause; they are not attributed to the script. After a scripted
download, stop Streamlit (if it is running) before the standalone indexing step
below.

### 5. Optional standalone indexing and validation

Use this step only after downloading outside Streamlit, such as with the
optional script or a direct Java request. Ensure Streamlit is stopped first:

```bash
python search-service/index_images.py
python scripts/dataset_summary.py --include-indexed
```

The indexer reads valid local image pixels, computes SHA-256 hashes, skips
already indexed content, removes stale path/hash records and inserts only new
embeddings.

### 6. Run evaluation

Stop Streamlit first, then run:

```bash
python scripts/evaluate_search.py --output-dir evaluation-results/new-run
```

Results are written to `evaluation-results/new-run/` so the historical CSVs in
`evaluation-results/` are preserved. Choose a new directory for each run. A run
against the current expanded collection is a new evaluation. Restart Streamlit
after evaluation if you want to continue using the UI.

### 7. Stop safely

Use `Ctrl+C` in the Java and Streamlit terminals. Wait for each process to exit.
The Streamlit shutdown hook closes its Milvus worker. A terminal Ctrl+C can also
print a worker `KeyboardInterrupt` traceback; the fresh test verified that its
lock was released and the database reopened successfully. Standalone indexing and
evaluation scripts close their worker when complete.

Milvus Lite permits one owner of the local database. Never run Streamlit at the
same time as standalone indexing, indexed summary or evaluation commands.

`downloads/`, `search-service/images.db`, virtual environments, local trust
configuration and other generated database files are excluded from Git.

## Dataset

The historical assessment benchmark contains five images for each of these
20 collection classes:

| Group | Classes |
|---|---|
| Animals | Elephant, Golden retriever, Cat, Penguin, Butterfly |
| Transport | Sports car, Bicycle, Airplane, Train |
| Landscapes | Snowy mountain, Waterfall, Beach, Desert |
| Food and drink | Pizza, Sushi, Strawberry, Coffee cup |
| Objects | Chair, Laptop, Guitar |

`downloads/manifest.csv` records Openverse ID, relative path, requested class,
title, tags, creator, licence, source URL and SHA-256 hash after a successful
download. A manifest row is a **class association**, not an independently
verified annotation. One image could legitimately be associated with more than
one class. The final audit on 9 December 2026 distinguishes three datasets:

| Dataset | Classes | Associations | Unique files / hashes | Indexed embeddings |
|---|---:|---:|---:|---:|
| Historical benchmark | 20 | 100 | 100 / 100 | 100 at evaluation time |
| Current local collection | 21 | 105 | 105 / 105 | 105 |
| Separate fresh-installation sample | 2 | 4 | 4 / 4 | 4 |

The current collection adds five `city lights` images shown in screenshot 03.
All original 100 image hashes remain intact. The current index has zero duplicate
embeddings; local validation found no missing files, hash mismatches or untracked
images. The separate installation used Elephant and Bicycle. No historical
evaluation was rerun for this audit.

The optional automated collector is sequential and waits between requests. It
records only valid saved images, preserves completed classes and reports
incomplete or failed classes instead of pretending that the requested total was
collected. The saved historical benchmark was collected through Streamlit's
manual Download & Index workflow after repeated HTTP 500 responses interrupted
reliable completion through the automated path. Both paths use the same Java
endpoint and manifest logic.

## Technical design decisions

| Decision | Why it was used | Trade-off |
|---|---|---|
| Java Spring Boot for fetching | Provides a typed REST boundary, input validation and clear timeout/retry handling. | The project uses two languages and two local runtimes. |
| Pretrained CLIP | Directly compares text and image pixels without generating captions or training a model. | Quality inherits CLIP's training biases and can fall on complex or negative descriptions. |
| Milvus Lite | Provides real vector search while remaining local and easy to reproduce. | It is a single-owner, local database rather than a multi-user production service. |
| Cosine similarity | Compares embedding direction and matches the configured CLIP retrieval design. | A similarity score is relative, not a calibrated probability of relevance. |
| SHA-256 deduplication | Reliably detects identical file bytes and prevents duplicate embeddings. | It cannot detect resized, cropped or visually similar duplicates. |
| Relative image paths | Keep index records portable when the repository moves. | The expected repository directory layout must remain intact. |
| CSV metadata | Is readable, inspectable and sufficient for 100 images without another database. | It offers limited concurrency and query support compared with a database. |
| Bounded retry and exponential backoff | Handles temporary 429, timeout and 5xx failures without aggressive traffic. | Repeated failures still stop after three attempts and can make collection slow. |
| Incremental indexing | Reuses existing hashes and updates only new or stale content. | It still scans local files to validate the current state. |
| Streamlit resource caching | Avoids loading CLIP and starting Milvus on every UI rerun. | Cached resources use memory until the app stops and some changes require a restart. |
| Independent Milvus subprocess | Keeps Milvus/FAISS native libraries separate from PyTorch and avoids the observed macOS OpenMP runtime conflict. | Adds a small JSON-over-stdin process boundary and requires clean shutdown. |
| Validation and visible error reporting | Invalid requests, failed downloads and unreadable images are reported instead of being silently treated as successful. | Some failures still require the user to retry collection or indexing. |

## Search evaluation

The reported metrics, manual judgments and timing results are from the original
100-image benchmark. Later demonstration downloads are excluded from those claims.

### Method

The evaluator loads CLIP and the Milvus worker once, performs one unmeasured
warm-up, and then:

1. Uses each of the 20 class names as a text query.
2. Retrieves the top five Milvus results.
3. Compares returned paths with manifest associations **after retrieval**.
4. Reports Precision@1, Precision@3, Precision@5 and Recall@5 per class.
5. Runs ten descriptive queries and exports the top three paths and scores for
   manual judgement.
6. Validates manifest paths and hashes against all indexed records.
7. Measures model startup, Milvus startup, text encoding, vector retrieval and
   warm pipeline latency with `time.perf_counter()`.

Precision@K is the number of distinct weak-label relevant results in the first K
positions divided by K. If fewer than K results are returned, missing positions
count as non-relevant. Recall@5 is the number of retrieved reference images
divided by all reference images for that class.

Precision@5 and Recall@5 are equal here because every class has exactly five
reference images and evaluation retrieves exactly five results: both are
`relevant hits / 5`.

### Per-class results

| Class | P@1 | P@3 | P@5 | R@5 |
|---|---:|---:|---:|---:|
| Airplane | 1.00 | 1.00 | 1.00 | 1.00 |
| Beach | 1.00 | 1.00 | 0.80 | 0.80 |
| Bicycle | 1.00 | 1.00 | 1.00 | 1.00 |
| Butterfly | 1.00 | 1.00 | 1.00 | 1.00 |
| Cat | 1.00 | 0.67 | 0.80 | 0.80 |
| Chair | 1.00 | 1.00 | 0.80 | 0.80 |
| Coffee cup | 1.00 | 1.00 | 0.80 | 0.80 |
| Desert | 1.00 | 0.67 | 0.40 | 0.40 |
| Elephant | 1.00 | 1.00 | 1.00 | 1.00 |
| Golden retriever | 1.00 | 1.00 | 1.00 | 1.00 |
| Guitar | 1.00 | 1.00 | 1.00 | 1.00 |
| Laptop | 1.00 | 1.00 | 1.00 | 1.00 |
| Penguin | 1.00 | 1.00 | 1.00 | 1.00 |
| Pizza | 1.00 | 1.00 | 1.00 | 1.00 |
| Snowy mountain | 1.00 | 1.00 | 0.60 | 0.60 |
| Sports car | 1.00 | 1.00 | 1.00 | 1.00 |
| Strawberry | 1.00 | 1.00 | 1.00 | 1.00 |
| Sushi | 1.00 | 1.00 | 1.00 | 1.00 |
| Train | 1.00 | 1.00 | 1.00 | 1.00 |
| Waterfall | 1.00 | 1.00 | 1.00 | 1.00 |
| **Macro average** | **1.00** | **0.967** | **0.91** | **0.91** |

Desert and Snowy mountain had the lowest Precision@5 and Recall@5. The pixel
review in [error analysis](docs/error-analysis.md) distinguishes clear retrieval
mistakes, partial visual overlap and weak-label issues; causes remain hypotheses.

Detailed files:

- [`class_metrics.csv`](evaluation-results/class_metrics.csv)
- [`class_ranked_results.csv`](evaluation-results/class_ranked_results.csv)
- [`dataset_validation.csv`](evaluation-results/dataset_validation.csv)
- [`query_timings.csv`](evaluation-results/query_timings.csv)
- [`performance_summary.csv`](evaluation-results/performance_summary.csv)

### Descriptive-query review

Ten descriptive queries produced 30 results. Manual review judged 28 relevant,
giving mean Precision@3 of 93.3%; nine queries scored 3/3. The query **“A black
and white bird that cannot fly”** scored 1/3. This is a subjective manual result,
not a ground-truth label or an automated metric.

Raw paths, ranks and similarity scores are in
[`natural_language_results.csv`](evaluation-results/natural_language_results.csv).

### Error analysis

Pixel review of all nine class-label mismatches found both genuine irrelevant
results and limits in the weak reference labels. The bicycle and guitar results
are clear retrieval errors. Other cases have real visual overlap: a beach image
contains desert-like sand, and a Golden retriever image contains deep snow.
One image collected as Snowy mountain visibly shows ocean waves; its Openverse
title describes “waves as snowy mountains,” so its Beach retrieval is
semantically reasonable even though the strict class metric marks it wrong.

A six-query Penguin diagnostic also showed wording sensitivity. “Penguin,”
“A black and white bird,” “A bird standing on ice,” and “A black and white
penguin” each returned three Penguin images. “A bird that cannot fly” returned
a bicycle, a Penguin and a butterfly, while the original longer query returned
a butterfly, a dark landscape collected as Desert and a Penguin. This
supports—but does not prove—the hypothesis that the abstract phrase “cannot
fly” is harder for this CLIP retrieval setup than direct visible wording.

See [`docs/error-analysis.md`](docs/error-analysis.md) for the nine mismatch
rows and pixel observations. The supplied aggregate manual judgments are saved
in [`manual_natural_language_judgments.csv`](evaluation-results/manual_natural_language_judgments.csv),
and the exploratory ranks are in
[`penguin_query_diagnostics.csv`](evaluation-results/penguin_query_diagnostics.csv).

## Automated testing

All 24 automated tests passed again in the final audit on 9 December 2026:

- 7 Java tests;
- 11 dataset and evaluation tests; and
- 6 Python search-service tests.

Run them from the repository root:

```bash
./mvnw test
source python/.venv/bin/activate
python -m unittest discover -s scripts -p 'test_*.py' -v
python -m unittest discover -s search-service -p 'test_*.py' -v
```

The tests use loopback/mock Openverse responses, temporary files, invalid image
bodies, synthetic embeddings, synthetic metric examples and isolated temporary
Milvus databases. They check important normal and failure paths without
downloading assessment images or loading CLIP for metric tests. Passing tests
reduces risk but does not prove exhaustive correctness.

## Known limitations

- The evaluation collection has only 100 images, so results may not generalize.
- Requested Openverse classes are weak labels, not independently verified
  annotations.
- The 28/30 descriptive-query result is a subjective manual judgement.
- CLIP may struggle with complex compositions, counting, fine details and
  negation; the black-and-white flightless-bird query was the weakest manual
  example.
- SHA-256 detects exact duplicates only, not visually similar images.
- Milvus Lite and this application are designed for one local user and one
  database owner at a time.
- Collection depends on Openverse and external image hosts, availability and
  rate limits. Upstream HTTP 500 and 504 responses were observed during
  collection; their root causes were not confirmed.
- Milvus Lite emitted an `mvccTs` timestamp warning during local query iteration.
  Current validation found no missing records, hash mismatches or duplicate
  embeddings, but that does not guarantee the warning is harmless everywhere.
- Similarity scores are not probabilities, and weak-label metrics do not prove
  human relevance for every query.

## Future improvements

These are practical next steps, not part of the current implementation:

- evaluate on a larger, more varied, human-reviewed dataset;
- store repeatable manual relevance judgements and use more than one reviewer;
- add perceptual or embedding-based near-duplicate analysis alongside SHA-256;
- improve collection observability and resume reporting during prolonged
  Openverse outages;
- add continuous integration for the existing test suites;
- compare alternative pretrained image-text encoders under the same evaluation;
  and
- move to a managed multi-user vector service only if scale requires it.

## Repository structure

```text
.
├── src/main/java/...             # Spring Boot API, downloader and CSV manifest
├── src/test/java/...             # Java unit and controller tests
├── search-service/
│   ├── app.py                    # Streamlit UI
│   ├── encoder.py                # Pretrained CLIP image/text encoding
│   ├── index_images.py           # Validation and incremental indexing
│   ├── vector_store.py           # Milvus client and worker wrapper
│   ├── milvus_worker.py          # Isolated Milvus subprocess
│   └── test_*.py                 # Search-service tests
├── scripts/
│   ├── collect_dataset.py        # Optional sequential 20-class collection
│   ├── dataset_summary.py        # Manifest/index summary and lock guard
│   ├── evaluate_search.py        # Retrieval, validation and timing evaluation
│   ├── maintenance/              # Explicit maintenance-only utilities
│   └── test_*.py                 # Dataset and metric tests
├── evaluation-results/           # Generated assessment evaluation CSVs
├── docs/
│   ├── screenshots/              # Real UI captures and capture guide
│   ├── error-analysis.md         # Part B mismatch and query analysis
│   ├── fresh-installation-validation.md
│   ├── submission-checklist.md   # Final audit and author actions
│   └── verification.md           # Source and command verification checklist
├── downloads/                    # Generated images + manifest; ignored by Git
└── search-service/images.db      # Generated Milvus Lite data; ignored by Git
```

See the [submission checklist](docs/submission-checklist.md),
[fresh installation report](docs/fresh-installation-validation.md), and
[original documentation audit](docs/verification.md).
The experimental notebooks and IDE workspace file are preserved locally but
ignored by Git; `scripts/maintenance/` contains guarded maintenance utilities.
None are setup instructions or required for submission validation.
No credentials, downloaded image collection or local database should be committed.
