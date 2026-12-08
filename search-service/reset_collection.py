from vector_store import (
    get_client,
    create_collection,
    COLLECTION_NAME
)

client = get_client()

if client.has_collection(COLLECTION_NAME):
    client.drop_collection(
        collection_name=COLLECTION_NAME
    )

create_collection(client)

print("Collection successfully reset.")