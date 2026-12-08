from collections import deque
import json
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
import threading

DB_PATH = Path(__file__).resolve().parent / "images.db"
COLLECTION_NAME = "image_embeddings"
EMBEDDING_DIM = 512
WORKER_SCRIPT = Path(__file__).resolve().with_name("milvus_worker.py")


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
    if not client.has_collection(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            dimension=EMBEDDING_DIM,
            metric_type="COSINE",
            vector_field_name="embedding",
            auto_id=True,
            enable_dynamic_field=True
        )

    client.load_collection(
        collection_name=COLLECTION_NAME
    )

    return True


def get_existing_hashes(client):
    return {
        record["image_hash"] for record in get_indexed_records(client)
        if record.get("image_hash")
    }


def get_indexed_records(client):
    iterator = client.query_iterator(
        collection_name=COLLECTION_NAME,
        filter="",
        output_fields=["id", "image_path", "image_hash"],
        batch_size=500,
    )
    try:
        records = []
        while batch := iterator.next():
            records.extend(batch)
        return records
    finally:
        iterator.close()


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


class MilvusSearchWorker:
    """Run Milvus Lite outside the PyTorch/Streamlit process."""

    def __init__(self, db_path=DB_PATH, timeout=30, create_if_missing=False):
        self._lock = threading.Lock()
        self._responses = Queue()
        self._stderr_lines = deque(maxlen=100)
        self._timeout = timeout
        command = [
            sys.executable,
            "-u",
            str(WORKER_SCRIPT),
            "--db-path",
            str(Path(db_path)),
        ]
        if create_if_missing:
            command.append("--create-if-missing")

        self._process = subprocess.Popen(
            command,
            cwd=str(WORKER_SCRIPT.parent),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self._stdout_thread = threading.Thread(
            target=self._read_stdout,
            name="milvus-worker-stdout",
            daemon=True,
        )
        self._stderr_thread = threading.Thread(
            target=self._read_stderr,
            name="milvus-worker-stderr",
            daemon=True,
        )
        self._stdout_thread.start()
        self._stderr_thread.start()

        try:
            status, payload = self._receive("start")
        except Exception:
            self.close()
            raise

        if status != "ready":
            self.close()
            raise RuntimeError(f"Milvus worker failed to start:\n{payload}")

    def _read_stdout(self):
        for line in self._process.stdout:
            self._responses.put(line)
        self._responses.put(None)

    def _read_stderr(self):
        for line in self._process.stderr:
            self._stderr_lines.append(line.rstrip())
            print(f"[milvus-worker] {line}", end="", file=sys.stderr)

    def _worker_error(self, operation):
        details = "\n".join(self._stderr_lines)
        message = (
            f"Milvus worker exited during {operation} "
            f"with code {self._process.poll()}"
        )
        return f"{message}\n{details}" if details else message

    def _receive(self, operation):
        try:
            line = self._responses.get(timeout=self._timeout)
        except Empty as error:
            if self._process.poll() is not None:
                raise RuntimeError(self._worker_error(operation)) from error
            raise TimeoutError(f"Milvus worker timed out during {operation}")

        if line is None:
            raise RuntimeError(self._worker_error(operation))

        try:
            response = json.loads(line)
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"Invalid Milvus worker response during {operation}: {line}"
            ) from error

        status = response.get("status")
        payload = response.get("payload")
        if status == "error":
            raise RuntimeError(f"Milvus worker error during {operation}:\n{payload}")

        return status, payload

    def search(self, text_features, top_k=3):
        embeddings = (
            text_features.tolist()
            if hasattr(text_features, "tolist")
            else text_features
        )
        return self._request(
            "search",
            {"embeddings": embeddings, "top_k": top_k},
        )

    def get_existing_hashes(self):
        return set(self._request("get_existing_hashes", None))

    def get_indexed_records(self):
        return self._request("get_indexed_records", None)

    def delete_records(self, ids):
        return self._request("delete_records", ids)

    def insert(self, records):
        return self._request("insert", records)

    def get_stats(self):
        return self._request("stats", None)

    def _request(self, command, payload):
        with self._lock:
            if self._process is None:
                raise RuntimeError("Milvus worker is closed")

            request = json.dumps({"command": command, "payload": payload})
            try:
                self._process.stdin.write(f"{request}\n")
                self._process.stdin.flush()
            except (BrokenPipeError, OSError) as error:
                raise RuntimeError(self._worker_error(command)) from error

            status, result = self._receive(command)

            if status != "result":
                raise RuntimeError(
                    f"Unexpected Milvus worker response: {status}"
                )

            return result

    def close(self):
        with self._lock:
            if self._process is None:
                return

            if self._process.poll() is None:
                try:
                    request = json.dumps({"command": "close", "payload": None})
                    self._process.stdin.write(f"{request}\n")
                    self._process.stdin.flush()
                except (BrokenPipeError, OSError):
                    pass

                try:
                    self._process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self._process.terminate()
                    self._process.wait(timeout=5)

            for stream in (
                self._process.stdin,
                self._process.stdout,
                self._process.stderr,
            ):
                if stream is not None:
                    stream.close()
            self._process = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback_value):
        self.close()
