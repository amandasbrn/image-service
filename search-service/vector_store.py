import multiprocessing
from pathlib import Path
import traceback

DB_PATH = Path(__file__).resolve().parent / "images.db"
COLLECTION_NAME = "image_embeddings"
EMBEDDING_DIM = 512


def get_client():
    # Connect to Milvus using DB_PATH
    # Return client

    # Keep this import local. Milvus Lite loads FAISS, whose macOS wheel bundles
    # a different OpenMP runtime from PyTorch. Importing and using both native
    # libraries in one process causes OMP Error #15.
    from pymilvus import MilvusClient

    client = MilvusClient(str(DB_PATH))

    return client


def create_collection(client):
    # Check whether collection exists
    # Create collection if it doesn't exist

    if not client.has_collection(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            dimension=EMBEDDING_DIM,
            metric_type="COSINE",
            vector_field_name="embedding",
            auto_id=True,
            enable_dynamic_field=True
        )
    return True


def insert_embeddings(client, records):
    # Insert records into collection
    # Return insertion result

    result = client.insert(
        collection_name=COLLECTION_NAME,
        data=records
    )

    return result


def search_embeddings(client, text_features, top_k=3):
    # Search Milvus using the supplied embedding
    # Return results[0]

    # Collections are released when a Milvus Lite database is reopened.
    # A released collection must be loaded into memory before it can be searched.
    client.load_collection(collection_name=COLLECTION_NAME)

    embeddings = (
        text_features.tolist()
        if hasattr(text_features, "tolist")
        else text_features
    )
    results = client.search(
        collection_name=COLLECTION_NAME,
        data=embeddings,
        anns_field="embedding",
        search_params={"metric_type": "COSINE"},
        limit=top_k,
        output_fields=["image_path"]
    )

    return results[0]


def _milvus_worker(connection, db_path):
    """Own Milvus Lite in a process that never imports PyTorch."""
    client = None

    try:
        from pymilvus import MilvusClient

        client = MilvusClient(str(db_path))
        client.load_collection(collection_name=COLLECTION_NAME)
        connection.send(("ready", None))

        while True:
            command, payload = connection.recv()

            if command == "close":
                break

            if command != "search":
                raise ValueError(f"Unsupported Milvus worker command: {command}")

            embeddings, top_k = payload
            results = search_embeddings(client, embeddings, top_k)
            # PyMilvus Hit objects retain protobuf-backed state and cannot be
            # pickled reliably. Return only plain Python data over the pipe.
            connection.send(("result", [dict(hit) for hit in results]))
    except EOFError:
        pass
    except Exception:
        try:
            connection.send(("error", traceback.format_exc()))
        except (BrokenPipeError, EOFError, OSError):
            pass
    finally:
        if client is not None:
            client.close()
        connection.close()


class MilvusSearchWorker:
    """Search Milvus Lite without loading FAISS into the PyTorch process."""

    def __init__(self, db_path=DB_PATH, timeout=30):
        context = multiprocessing.get_context("spawn")
        parent_connection, child_connection = context.Pipe()

        self._connection = parent_connection
        self._timeout = timeout
        self._process = context.Process(
            target=_milvus_worker,
            args=(child_connection, Path(db_path)),
            name="milvus-search-worker",
            daemon=True
        )
        self._process.start()
        child_connection.close()

        try:
            status, payload = self._receive("start")
        except Exception:
            self.close()
            raise

        if status != "ready":
            self.close()
            raise RuntimeError(f"Milvus worker failed to start:\n{payload}")

    def _receive(self, operation):
        if not self._connection.poll(self._timeout):
            if not self._process.is_alive():
                raise RuntimeError(
                    f"Milvus worker exited during {operation} "
                    f"with code {self._process.exitcode}"
                )
            raise TimeoutError(f"Milvus worker timed out during {operation}")

        try:
            status, payload = self._connection.recv()
        except EOFError as error:
            raise RuntimeError(
                f"Milvus worker disconnected during {operation} "
                f"with code {self._process.exitcode}"
            ) from error
        if status == "error":
            raise RuntimeError(f"Milvus worker error during {operation}:\n{payload}")

        return status, payload

    def search(self, text_features, top_k=3):
        embeddings = (
            text_features.tolist()
            if hasattr(text_features, "tolist")
            else text_features
        )
        self._connection.send(("search", (embeddings, top_k)))
        status, results = self._receive("search")

        if status != "result":
            raise RuntimeError(f"Unexpected Milvus worker response: {status}")

        return results

    def close(self):
        if getattr(self, "_connection", None) is None:
            return

        if self._process.is_alive():
            try:
                self._connection.send(("close", None))
            except (BrokenPipeError, EOFError, OSError):
                pass
            self._process.join(timeout=5)

        if self._process.is_alive():
            self._process.terminate()
            self._process.join(timeout=5)

        self._connection.close()
        self._connection = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback_value):
        self.close()
