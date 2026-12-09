# Documentation verification checklist

Historical check on 8 December 2026 against the original 100-image benchmark.
For current counts, screenshots and final test results, see
[submission checklist](submission-checklist.md) and
[fresh installation validation](fresh-installation-validation.md).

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

The 28/30 descriptive-query relevance count is the supplied manual judgement of
the 30 raw results. The evaluator intentionally does not assign those relevance
labels automatically.

## Commands checked

| Command | Verification |
|---|---|
| `./mvnw test` | Executed successfully: 7 Java tests passed. |
| `python3 -m unittest discover -s scripts -p 'test_*.py' -v` | Executed successfully: 11 dataset/evaluation tests passed. |
| `python/.venv/bin/python -m unittest discover -s search-service -p 'test_*.py' -v` | Executed successfully: 6 search-service tests passed. |
| `python scripts/collect_dataset.py --limit 5` | Source-checked; uses the implemented endpoint and resumes complete classes. |
| `python search-service/index_images.py` | Source-checked; uses incremental hashing and the isolated worker. |
| `python -m streamlit run search-service/app.py` | Source-checked and current local service observed on port 8501. |
| `python scripts/evaluate_search.py` | Executed with Streamlit stopped to generate the current evaluation CSVs. |
| `python scripts/dataset_summary.py` | Executed against the final manifest. |

## Follow-up status

- All six real screenshots have been supplied and locally inspected.
- The optional video is unlinked and has not been reviewed for publication.
- Original manual judgments are preserved in the separate manual CSV; they must
  not be applied to a newly collected dataset without new review.
- Image-use, notebook privacy and GitHub rendering checks are tracked in the
  final submission checklist.
