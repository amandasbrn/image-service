from pathlib import Path
from PIL import Image
import hashlib
from encoder import load_model, encode_images
from vector_store import MilvusSearchWorker

IMAGE_DIR = Path(__file__).resolve().parent.parent / "downloads"
BATCH_SIZE = 16
VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def calculate_hash(image_path):
    with open(image_path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def filter_unique_images(images, existing_hashes):
    seen_hashes = set(existing_hashes)
    unique_images = []

    for image_path in images:
        image_hash = calculate_hash(image_path)

        if image_hash not in seen_hashes:
            seen_hashes.add(image_hash)
            unique_images.append(image_path)

    return unique_images


def discover_images(image_dir=IMAGE_DIR):
    # Find all valid image files
    # Return list of image paths
    images = [
        str(p)
        for p in image_dir.rglob("*")
        if p.is_file()
        and p.suffix.lower() in VALID_EXTENSIONS
    ]
    return sorted(images)


def generate_records(images, model, processor):
    records = []

    for start in range(0, len(images), BATCH_SIZE):
        # 1. Select batch paths
        batch_paths = images[start:start + BATCH_SIZE]

        # 2. Load images using PIL
        batch_images = [
            Image.open(p).convert("RGB")
            for p in batch_paths
        ]

        # 3. Call encode_images()
        image_features = encode_images(batch_images, model, processor)

        # 4. Pair paths and embeddings using zip()
        img_embed_pair = zip(batch_paths, image_features)

        # 5. Append dictionaries to records
        for image_path, embedding in img_embed_pair:
            records.append({
                "image_path": Path(image_path).relative_to(IMAGE_DIR).as_posix(),
                "image_hash": calculate_hash(image_path),
                "embedding": embedding.tolist()
            })

    return records

def index_new_images(vector_store, model, processor):

    images = discover_images(IMAGE_DIR)

    existing_hashes = vector_store.get_existing_hashes()

    new_images = filter_unique_images(
        images, existing_hashes
    )

    summary = {
        "discovered": len(images),
        "existing_hashes": len(existing_hashes),
        "skipped": len(images) - len(new_images),
        "inserted": 0
    }

    if not new_images:
        return summary

    records = generate_records(
        new_images,
        model,
        processor
    )

    result = vector_store.insert(records)

    summary["inserted"] = result["insert_count"]

    return summary

def main():
    # 1. Discover images
    images = discover_images(IMAGE_DIR)

    # Milvus/gRPC/FAISS live only in this worker subprocess. The parent process
    # can use PyTorch without loading a second OpenMP runtime or forking gRPC.
    with MilvusSearchWorker(create_if_missing=True) as vector_store:
        existing_hashes = vector_store.get_existing_hashes()
        new_images = filter_unique_images(images, existing_hashes)

        print("Total images discovered:", len(images))
        print("Existing hashes:", len(existing_hashes))
        print("Images to index:", len(new_images))
        print("Skipped images:", len(images) - len(new_images))

        # If all images are indexed, CLIP does not need to be loaded.
        if not new_images:
            print("No new images to index.")
            return

        model, processor = load_model()
        records = generate_records(new_images, model, processor)
        result = vector_store.insert(records)

        print("Insertion result:", result)
        print("Total records generated:", len(records))

if __name__ == "__main__":
    main()
