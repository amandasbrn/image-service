# Semantic Image Search

This project is a local semantic image search engine development. The user types a description such as
“an animal with a long trunk.” Streamlit then shows the closest local images.
Openverse supplies images, CLIP creates image/text embeddings, and Milvus Lite
performs cosine-similarity search.

The app runs on a laptop. It does not train or fine-tune a model. It keeps
images, metadata and vectors separate.

## System Architecture

```mermaid
flowchart TB
    subgraph FETCH["1. Image Fetcher — Java Spring Boot"]
        JAVA["REST API"]
        OPEN["Openverse API"]
        JAVA <-->|HTTP requests| OPEN
    end

    FILES[("Local image storage")]

    subgraph INGEST["2. Ingestion Pipeline — Python"]
        VALID["Image validation and deduplication"]
        IMG["CLIP image encoder"]
        VALID --> IMG
    end

    DB[("Milvus Lite<br/>Vector database")]

    subgraph SEARCH["3. Search Web App — Streamlit"]
        UI["User interface"]
        TEXT["CLIP text encoder"]
        GRID["Ranked image grid"]
        UI -->|Text query| TEXT
    end

    UI -->|Download and Index| JAVA
    JAVA -->|Save images| FILES
    JAVA -->|Download complete| UI
    UI -->|Trigger indexing| VALID
    FILES --> VALID
    IMG -->|512-D embeddings| DB
    TEXT -->|512-D query vector| DB
    DB -->|Cosine Top-K matches| GRID
    FILES -->|Read images| GRID
```

The system has three parts. Java Spring Boot collects images from Openverse.
Python turns image pixels into searchable embeddings. Streamlit provides the
natural-language search interface.

CLIP maps images and text into the same 512-dimensional space. Milvus Lite uses
cosine similarity to retrieve images. SHA-256 hashing prevents duplicate
embeddings when indexing runs again.

Milvus runs in an isolated subprocess to avoid the observed OpenMP conflict.
Metadata stays separate for provenance and offline evaluation. It never changes
search ranking.

The detailed data flow is in
[`docs/architecture.md`](docs/architecture.md). The optional automated collector,
CSV manifest and offline evaluation remain documented in their relevant sections
below.

## Setup and Run

Follow these steps from the repository root. Use one terminal for Java and one
for Streamlit.

### 1. Check prerequisites

- Git
- Python 3.11
- JDK 21 target (development and testing used JDK 27; JDK 21 was not independently validated)
- Internet access for packages, Openverse and the first CLIP model load

The fresh-installation check used Python 3.11.15 on macOS Apple Silicon. It
reused Maven, pip and Hugging Face caches on the same laptop. Windows and Linux
were not tested. See the [fresh-installation report](docs/fresh-installation-validation.md).

### 2. Clone and install

```bash
git clone https://github.com/amandasbrn/image-service.git
cd image-service
python3.11 -m venv python/.venv
source python/.venv/bin/activate
python -m pip install -r search-service/requirements.txt
```

On Windows, use `python\.venv\Scripts\activate` and `mvnw.cmd` instead of `./mvnw`.

### 3. Start the Java API

Terminal A:

```bash
./mvnw spring-boot:run
```

Check that it is running:

```bash
curl http://localhost:8080/status
```

The download endpoint is `POST /images/download?query=Golden%20retriever&limit=5`.
It returns found, downloaded, reused, failed and manifest-association counts.

### 4. Download and index with Streamlit (recommended)

Terminal B:

```bash
source python/.venv/bin/activate
python -m streamlit run search-service/app.py
```

Open `http://localhost:8501`. In the sidebar:

1. Enter a class name.
2. Choose an image count.
3. Click **Download & Index**.

The button calls Java, saves valid files, updates the CSV manifest and indexes
new images. Repeat for each class. This workflow collected the historical
100-image benchmark.

For a small installation check, download `Elephant` with limit `2`, then
`Bicycle` with limit `2`. Openverse may return different images and scores on a
new run.

When using **Download & Index**, do not run `index_images.py` separately.

### 5. Search

Use the Streamlit search box. Enter a natural-language description and choose
the number of results.

### 6. Optional CLI collection and standalone indexing

The sequential collector is optional. It uses the same Java endpoint, adds
manifest rows, and does not index images:

```bash
source python/.venv/bin/activate
python scripts/collect_dataset.py --limit 5 --dry-run
python scripts/collect_dataset.py --limit 5
```

Repeated HTTP 500 responses blocked reliable historical completion through this
path. These were upstream failures with an unconfirmed cause, not failures
attributed to the script.

If you use the CLI collector, stop Streamlit first, then index and check Milvus:

```bash
python search-service/index_images.py
python scripts/dataset_summary.py --include-indexed
```

### 7. Evaluate and test

Stop Streamlit before standalone evaluation. Use a new output directory so the
historical CSVs stay unchanged:

```bash
python scripts/evaluate_search.py --output-dir evaluation-results/new-run
```

Run all tests from the repository root:

```bash
./mvnw test
source python/.venv/bin/activate
python -m unittest discover -s scripts -p 'test_*.py' -v
python -m unittest discover -s search-service -p 'test_*.py' -v
```

### 8. Stop safely

Milvus Lite allows one owner at a time. Do not run Streamlit together with
standalone indexing, `dataset_summary.py --include-indexed` or evaluation. Stop
Java and Streamlit with `Ctrl+C` and wait for the worker to exit. The fresh check
printed a shutdown `KeyboardInterrupt`, but released the lock successfully.

Generated downloads, virtual environments and `search-service/images.db` are
excluded from Git.

## Dataset

The original benchmark has five images for each of these 20 requested classes:

| Group | Classes |
|---|---|
| Animals | Elephant, Golden retriever, Cat, Penguin, Butterfly |
| Transport | Sports car, Bicycle, Airplane, Train |
| Landscapes | Snowy mountain, Waterfall, Beach, Desert |
| Food and drink | Pizza, Sushi, Strawberry, Coffee cup |
| Objects | Chair, Laptop, Guitar |

| Dataset | Classes | Associations | Unique files / hashes | Indexed embeddings |
|---|---:|---:|---:|---:|
| Historical benchmark | 20 | 100 | 100 / 100 | 100 |
| Current local collection | 21 | 105 | 105 / 105 | 105 |
| Separate fresh-installation sample | 2 | 4 | 4 / 4 | 4 |

The current collection adds five `city lights` images for demonstration. A CSV
row is a class association, not independently verified ground truth; one image
may have multiple associations. Metadata is used for documentation and offline
evaluation only. Fresh Openverse collection can return different images.

## Technical Design Decisions

| Decision | Reason and trade-off |
|---|---|
| Pretrained CLIP | Places images and text in one space without captions or training. Quality inherits model bias and can fall on complex or negated descriptions. |
| Cosine similarity | Matches embedding direction for Top-K ranking. Scores are relative, not probabilities. |
| Milvus Lite | Gives local vector search without another service. It is single-user and single-owner. |
| SHA-256 plus incremental indexing | Prevents exact duplicate embeddings and updates only new/stale files. It cannot detect resized or visually similar duplicates. |
| Separate CSV metadata | Keeps provenance and weak labels inspectable without another database. Metadata never affects embeddings or ranking. |
| Bounded retries and exponential backoff | Handles temporary timeout, 429 and 5xx failures without aggressive traffic. Persistent upstream failures still require a retry. |
| Streamlit resource caching | Avoids reloading CLIP and Milvus on every UI rerun. Cached resources use memory until shutdown. |
| Independent Milvus subprocess | Avoids the observed native OpenMP conflict between PyTorch and Milvus/FAISS. Adds a small process boundary and requires clean shutdown. |

## Application Demonstration

These are representative real screenshots:

![Semantic image search overview](docs/screenshots/01-search-overview.png)

![Natural-language search results](docs/screenshots/02-natural-language-search.png)

![Download and index workflow](docs/screenshots/03-download-and-index.png)

Additional real captures are available in [docs/screenshots](docs/screenshots/):
[mixed-category search](docs/screenshots/04-mixed-category-search.png),
[error handling](docs/screenshots/05-error-handling.png), and
[semantic limitation](docs/screenshots/06-semantic-limitation.png).

## Automated Testing

The latest run passed all 24 tests:

| Testing type | Tests | Result |
|---|---:|---:|
| Unit and isolated logic | 18 | Passed |
| Component and integration | 6 | Passed |
| **Automated total** | **24** | **Passed** |

JUnit and Mockito cover Java behavior. MockMvc checks the controller. Python
`unittest` covers collection, metrics, indexing and the HTTP client. Tests use
temporary files, mocked dependencies, local HTTP responses, synthetic embeddings
and isolated databases. They include unit and component/integration checks; they
are not all unit tests.

Manual end-to-end validation is separate from these 24 tests. It covered live
downloads, browser search, repeat indexing, persistence after restart and Milvus
lock release. See the detailed [testing guide](docs/testing.md) and
[fresh-installation report](docs/fresh-installation-validation.md).

## Search Evaluation

All results below refer to the original 100-image benchmark, not the current
105-image local collection:

| Evaluation | Result |
|---|---:|
| Class Precision@1 | **100.0%** |
| Class Precision@3 | **96.7%** |
| Class Precision@5 | **91.0%** |
| Class Recall@5 | **91.0%** |
| Manual natural-language relevance | **28 / 30** |
| Manual natural-language Precision@3 | **93.3%** |
| Mean warm retrieval latency | **7.764 ms** |

The 7.764 ms warm search latency measures the initialized local Python retrieval
pipeline, including text encoding and vector retrieval. It excludes browser
rendering, image downloading and network latency.

The evaluator encodes class and descriptive queries with CLIP, retrieves vectors
from Milvus, and applies manifest associations only after retrieval as weak
labels. It exports [class metrics](evaluation-results/class_metrics.csv),
[ranked results](evaluation-results/class_ranked_results.csv),
[natural-language results](evaluation-results/natural_language_results.csv),
[timings](evaluation-results/query_timings.csv), and
[performance summary](evaluation-results/performance_summary.csv). The nine
mismatches and Penguin diagnostic are in [docs/error-analysis.md](docs/error-analysis.md).
These metrics do not guarantee human relevance. Natural-language judgements are
subjective.

## Known Limitations and Future Improvements

| Limitation | Practical next step |
|---|---|
| Small 100-image benchmark and weak reference labels | Build a larger, human-reviewed collection with multiple reviewers. |
| Complex descriptions, negation and subjective relevance | Add broader manual relevance tests and query categories. |
| SHA-256 finds exact duplicates only | Add perceptual or embedding-based near-duplicate checks. |
| Openverse availability, rate limits and observed HTTP 500/504 responses | Improve outage observability and resume reporting. |
| Local, single-owner Milvus architecture | Use a managed multi-user vector service only if scale requires it. |
| Automated retry behavior is not exhaustively covered against live upstreams | Add controlled integration tests without weakening rate limits. |
| Runtime and cross-platform validation is limited | Repeat the documented setup on supported JDK/Python combinations and operating systems. |

Milvus emitted an `mvccTs` timestamp warning during local validation. No missing
records, hash mismatches or duplicate embeddings were observed.

## Supporting Documentation

- [Detailed architecture](docs/architecture.md) — implementation-level data flow.
- [Error analysis](docs/error-analysis.md) — mismatch rows, pixel review and Penguin diagnostics.
- [Fresh installation validation](docs/fresh-installation-validation.md) — same-laptop fresh-check evidence and limitations.
- [Testing guide](docs/testing.md) — automated test cases and manual validation.
- [Evaluation CSVs](evaluation-results/) — preserved benchmark outputs and manual judgements.

## Repository Structure

```text
.
├── src/main/java/...             # Spring Boot API, downloader and CSV manifest
├── src/test/java/...             # Java tests
├── search-service/               # Streamlit, CLIP, indexing and Milvus worker
├── scripts/                      # Collection, summaries, evaluation and tests
├── evaluation-results/           # Preserved benchmark CSVs
├── docs/                         # Architecture, validation and screenshots
├── downloads/                    # Generated images and manifest; ignored by Git
└── search-service/images.db      # Generated Milvus Lite database; ignored by Git
```

Do not commit credentials, downloaded images, virtual environments or local
databases.
