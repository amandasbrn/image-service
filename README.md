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
