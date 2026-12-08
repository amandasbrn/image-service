from vector_store import get_client, COLLECTION_NAME, DB_PATH

client = get_client()

print(DB_PATH)
print(client.list_collections())
print(client.get_collection_stats(
    collection_name=COLLECTION_NAME
))