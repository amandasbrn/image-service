from vector_store import MilvusSearchWorker


def main():
    # Keep PyTorch out of the module-level imports. A macOS spawned process
    # re-imports this module before running the Milvus worker target.
    from encoder import load_model, encode_text

    model, processor = load_model()

    features = encode_text(
        "An elephant standing on grass",
        model,
        processor
    )

    # PyTorch stays in this process. Milvus Lite and its FAISS dependency run
    # in a spawned worker, so macOS never loads both libomp copies together.
    with MilvusSearchWorker() as vector_store:
        results = vector_store.search(features, top_k=3)

    for hit in results:
        print(hit["entity"]["image_path"])
        print(hit["distance"])


if __name__ == "__main__":
    main()
