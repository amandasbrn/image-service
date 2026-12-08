import argparse
import json
import sys
import traceback

from vector_store import (
    COLLECTION_NAME,
    create_collection,
    get_existing_hashes,
    get_indexed_records,
    insert_embeddings,
    search_embeddings,
)


def send(status, payload=None):
    sys.stdout.write(json.dumps({"status": status, "payload": payload}) + "\n")
    sys.stdout.flush()


def handle_request(client, command, payload):
    if command == "search":
        results = search_embeddings(
            client,
            payload["embeddings"],
            payload["top_k"],
        )
        return [dict(hit) for hit in results]
    if command == "get_existing_hashes":
        return sorted(get_existing_hashes(client))
    if command == "get_indexed_records":
        return get_indexed_records(client)
    if command == "delete_records":
        return client.delete(collection_name=COLLECTION_NAME, ids=payload)
    if command == "insert":
        result = insert_embeddings(client, payload)
        return {
            "insert_count": int(result["insert_count"]),
            "ids": [int(record_id) for record_id in result["ids"]],
        }
    if command == "stats":
        return dict(client.get_collection_stats(COLLECTION_NAME))
    raise ValueError(f"Unsupported Milvus worker command: {command}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db-path", required=True)
    parser.add_argument("--create-if-missing", action="store_true")
    args = parser.parse_args()

    client = None
    try:
        from pymilvus import MilvusClient

        client = MilvusClient(args.db_path)
        if args.create_if_missing:
            create_collection(client)
        elif not client.has_collection(COLLECTION_NAME):
            raise RuntimeError(
                "Collection not found. Run index_images.py first."
            )
        else:
            client.load_collection(collection_name=COLLECTION_NAME)

        send("ready")

        for line in sys.stdin:
            request = json.loads(line)
            command = request.get("command")
            if command == "close":
                break

            try:
                result = handle_request(client, command, request.get("payload"))
                send("result", result)
            except Exception:
                send("error", traceback.format_exc())
    except Exception:
        send("error", traceback.format_exc())
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    main()
