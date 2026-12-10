# Detailed Architecture

This document keeps the detailed implementation flow. The main
[README](../README.md) uses a simpler three-component diagram for quick review.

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

The CSV manifest stores Openverse provenance and requested classes. It supports
documentation and offline evaluation only. Metadata, filenames and class names
never create CLIP embeddings or change ranking.

The optional collector uses the same Java endpoint as Streamlit. The worker
keeps Milvus Lite separate from Streamlit and PyTorch to avoid the observed
native OpenMP conflict.
