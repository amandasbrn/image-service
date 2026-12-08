# from vector_store import get_client, COLLECTION_NAME, DB_PATH

# client = get_client()

# print(DB_PATH)
# print(client.list_collections())
# print(client.get_collection_stats(
#     collection_name=COLLECTION_NAME
# ))

from vector_store import (
    get_client,
    COLLECTION_NAME,
    get_existing_hashes
)

client = get_client()
client.load_collection(COLLECTION_NAME)

client.load_collection(COLLECTION_NAME)

records = client.query(
    collection_name=COLLECTION_NAME,
    filter="",
    output_fields=["id", "image_path", "image_hash"],
    limit=100
)

old_ids = [
    record["id"]
    for record in records
    if not record.get("image_hash")
]

if old_ids:
    result = client.delete(
        collection_name=COLLECTION_NAME,
        ids=old_ids
    )

print(client.get_collection_stats(
    collection_name=COLLECTION_NAME
))

print("Stored unique hashes:",
      len(get_existing_hashes(client)))

# print(client.get_collection_stats(
#     collection_name=COLLECTION_NAME
# ))

# print("Stored unique hashes:",
#       len(get_existing_hashes(client)))