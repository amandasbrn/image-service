"""Maintenance only: irreversibly reset the local Milvus collection."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "search-service"))
from vector_store import COLLECTION_NAME, create_collection, get_client


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-reset", action="store_true", required=True)
    args = parser.parse_args()
    client = get_client()
    try:
        if client.has_collection(COLLECTION_NAME):
            client.drop_collection(collection_name=COLLECTION_NAME)
        create_collection(client)
    finally:
        client.close()
    print("Collection reset.")


if __name__ == "__main__":
    main()
