# Semantic Image Search

A local semantic image search application built for the Bank MAS Machine
Learning Engineer take-home assessment. A user can search with natural language,
such as “an animal with a long trunk”, and see the most similar images ranked by
a pretrained CLIP model and Milvus Lite.

The project also includes reproducible Openverse collection, CSV metadata
tracking, incremental indexing, dataset validation, retrieval evaluation and
automated tests. It does not train or fine-tune a model.

## Demonstration

The Streamlit application supports:

- natural-language image search with configurable Top-K results;
- ranked images with cosine similarity scores;
- manual Openverse download and indexing from the sidebar; and
- visible warnings and errors for invalid input, failed services and missing
  local files.

Real screenshots are intentionally not embedded yet. This avoids broken links
and fabricated UI images. Add the files below using the capture guide in
[`docs/screenshots/README.md`](docs/screenshots/README.md), then enable their
corresponding Markdown image blocks.

| Planned screenshot | Purpose | Status |
|---|---|---|
| `01-search-overview.png` | Main search screen and controls | Awaiting real capture |
| `02-natural-language-search.png` | Descriptive query with ranked results | Awaiting real capture |
| `03-download-and-index.png` | Sidebar download and indexing summary | Awaiting real capture |
| `04-mixed-category-search.png` | Results drawn from different classes | Awaiting real capture |
| `05-error-handling.png` | A real warning or handled error | Awaiting real capture |
| `06-semantic-limitation.png` | Optional example of a known limitation | Awaiting real capture |

<!-- After docs/screenshots/01-search-overview.png exists, add:
![Semantic image search overview](docs/screenshots/01-search-overview.png)
-->
<!-- After docs/screenshots/02-natural-language-search.png exists, add:
![Natural-language search results](docs/screenshots/02-natural-language-search.png)
-->
<!-- After docs/screenshots/03-download-and-index.png exists, add:
![Download and index workflow](docs/screenshots/03-download-and-index.png)
-->
<!-- After docs/screenshots/04-mixed-category-search.png exists, add:
![Mixed-category semantic results](docs/screenshots/04-mixed-category-search.png)
-->
<!-- After docs/screenshots/05-error-handling.png exists, add:
![Handled application error](docs/screenshots/05-error-handling.png)
-->
<!-- Optional: after docs/screenshots/06-semantic-limitation.png exists, add:
![Example semantic-search limitation](docs/screenshots/06-semantic-limitation.png)
-->
<!-- Optional demonstration video: replace this comment with a real reviewed link. -->

## Key results

### Verified dataset and index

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
        AUTO["Automated collection script<br/>scripts/collect_dataset.py"]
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

    AUTO -->|class query and limit| JAVA
    UI -->|Download & Index: download request| JAVA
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
| Collection client | Python 3.11, Requests | Reproducible sequential 20-class collection |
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
installed Oracle JDK 27, but JDK 21 is the reproducible target declared in
`pom.xml`. The application was validated on macOS; other operating systems were
not part of this assessment.

### 1. Clone and install

```bash
git clone https://github.com/amandasbrn/image-service.git
cd image-service

java -version
python3 --version

python3 -m venv python/.venv
source python/.venv/bin/activate
python -m pip install --upgrade pip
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

### 3. Collect the dataset

In terminal B, keep Java running and activate the virtual environment:

```bash
source python/.venv/bin/activate
python scripts/collect_dataset.py --limit 3 --dry-run
python scripts/collect_dataset.py --limit 3
python scripts/collect_dataset.py --limit 5
python scripts/dataset_summary.py
```

Starting with three images per class makes recovery from Openverse timeouts
faster. The second run resumes incomplete classes; it does not discard successful
downloads. The final command requests five manifest-backed images per class.

Manual alternative: start Streamlit as shown below, keep Java running, and use
the **Download & Index** sidebar form. That path downloads and indexes in one UI
action. Do not run the standalone indexer at the same time.

### 4. Build or update the vector index

Make sure Streamlit is stopped, then run:

```bash
python search-service/index_images.py
```

The indexer reads valid local image pixels, computes SHA-256 hashes, skips
already indexed content, removes stale path/hash records and inserts only new
embeddings.

While Streamlit is still stopped, verify the final index count:

```bash
python scripts/dataset_summary.py --include-indexed
```

### 5. Start semantic search

```bash
python -m streamlit run search-service/app.py
```

Open the local URL printed by Streamlit, normally
`http://localhost:8501`. The first run may download the pretrained CLIP model.

### 6. Run evaluation

Stop Streamlit first, then run:

```bash
python scripts/evaluate_search.py
```

Results are written to `evaluation-results/`. Restart Streamlit after the
evaluation if you want to continue using the UI.

### 7. Stop safely

Use `Ctrl+C` in the Java and Streamlit terminals. Wait for each process to exit.
The Streamlit shutdown hook closes its Milvus worker. Standalone indexing and
evaluation scripts close their worker when complete.

Milvus Lite permits one owner of the local database. Never run Streamlit at the
same time as standalone indexing, indexed summary or evaluation commands.

`downloads/`, `search-service/images.db`, virtual environments, local trust
configuration and other generated database files are excluded from Git.

## Dataset

The final local assessment dataset contains five images for each class:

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
one class, although the current validated collection has 100 unique images and
100 associations.

The automated collector is sequential and waits between requests. It records
only valid saved images, preserves completed classes and reports incomplete or
failed classes instead of pretending that the requested total was collected.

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

Desert and Snowy mountain had the lowest Precision@5 and Recall@5. Their ranked
results are available for inspection, but this README does not claim a cause;
the result images need human review before drawing conclusions about visual
confusion or label quality.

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

## Automated testing

All 24 automated tests passed in the verified run:

- 7 Java tests;
- 11 dataset and evaluation tests; and
- 6 Python search-service tests.

Run them from the repository root:

```bash
./mvnw test
python3 -m unittest discover -s scripts -p 'test_*.py' -v
python/.venv/bin/python -m unittest discover \
  -s search-service -p 'test_*.py' -v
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
  rate limits. Upstream HTTP 504 responses were observed during collection.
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
│   ├── collect_dataset.py        # Sequential 20-class collection
│   ├── dataset_summary.py        # Manifest/index summary and lock guard
│   ├── evaluate_search.py        # Retrieval, validation and timing evaluation
│   ├── maintenance/              # Explicit maintenance-only utilities
│   └── test_*.py                 # Dataset and metric tests
├── evaluation-results/           # Generated assessment evaluation CSVs
├── docs/
│   ├── screenshots/              # Real UI captures supplied separately
│   └── verification.md           # Source and command verification checklist
├── downloads/                    # Generated images + manifest; ignored by Git
└── search-service/images.db      # Generated Milvus Lite data; ignored by Git
```

See [`docs/verification.md`](docs/verification.md) for the documentation claim
and command audit. No credentials, downloaded image collection or local database
should be committed.
