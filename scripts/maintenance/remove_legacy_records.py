"""Maintenance only: remove old Milvus records with no image_hash."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "search-service"))
from vector_store import COLLECTION_NAME, get_client, get_indexed_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-delete", action="store_true", required=True)
    parser.parse_args()
    client = get_client()
    try:
        client.load_collection(COLLECTION_NAME)
        ids = [row["id"] for row in get_indexed_records(client) if not row.get("image_hash")]
        if ids:
            client.delete(collection_name=COLLECTION_NAME, ids=ids)
        print(f"Removed {len(ids)} legacy records.")
    finally:
        client.close()


if __name__ == "__main__":
    main()
