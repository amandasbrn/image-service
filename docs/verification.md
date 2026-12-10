# Documentation verification checklist

This check covers the original 100-image benchmark from 8 December 2026.
For current counts, screenshots and final tests, see the [submission
checklist](submission-checklist.md) and [fresh installation
validation](fresh-installation-validation.md).

## Claims verified from source or generated files

| Claim | Evidence |
|---|---|
| Main download API is `POST /images/download` | `ImageController.java`, `image_client.py` |
| Openverse calls use bounded retry/backoff | `ImageService.fetchWithRetry` |
| Downloaded bodies are validated as images | `ImageService.isValidImage` |
| Manifest metadata is separate from embeddings | `DatasetManifest.java`, `index_images.py`, `encoder.py` |
| CLIP model is `openai/clip-vit-base-patch32` | `search-service/encoder.py` |
| Image embeddings use decoded RGB pixels | `search-service/index_images.py` |
| Search uses cosine similarity and Top-K | `search-service/vector_store.py` |
| Milvus runs in an independent subprocess | `MilvusSearchWorker`, `milvus_worker.py` |
| Streamlit caches CLIP and the worker | `@st.cache_resource` in `app.py` |
| Dataset contains 20 classes and 100 unique files/hashes | `downloads/manifest.csv`, `dataset_summary.py` |
| Index validation found 100 valid references and no mismatches | `evaluation-results/dataset_validation.csv` |
| Class metrics and 14 perfect P@5 classes | `evaluation-results/class_metrics.csv` |
| Performance figures | `evaluation-results/performance_summary.csv` |
| Raw descriptive-query ranks and scores | `evaluation-results/natural_language_results.csv` |
| Generated images and databases are excluded from Git | `.gitignore` |

The 28/30 descriptive-query count comes from the supplied manual review of 30
raw results. The evaluator does not assign these labels automatically.

## Commands checked

| Command | Verification |
|---|---|
| `./mvnw test` | Passed: 7 Java tests. |
| `python3 -m unittest discover -s scripts -p 'test_*.py' -v` | Passed: 11 dataset/evaluation tests. |
| `python/.venv/bin/python -m unittest discover -s search-service -p 'test_*.py' -v` | Passed: 6 search-service tests. |
| `python scripts/collect_dataset.py --limit 5` | Source-checked. Uses the implemented endpoint and resumes complete classes. |
| `python search-service/index_images.py` | Source-checked. Uses incremental hashing and the isolated worker. |
| `python -m streamlit run search-service/app.py` | Source-checked. Local service observed on port 8501. |
| `python scripts/evaluate_search.py` | Ran with Streamlit stopped and wrote the evaluation CSVs. |
| `python scripts/dataset_summary.py` | Ran against the final manifest. |

## Follow-up status

- All six real screenshots were supplied and inspected locally.
- The optional video is unlinked and was not reviewed for publication.
- Original manual judgments remain in a separate CSV. Do not apply them to a
  new dataset without a new review.
- The final submission checklist tracks image-use, notebook privacy and GitHub
  rendering checks.
