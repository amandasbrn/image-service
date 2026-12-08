"""Index valid local images without loading Milvus in the CLIP process."""

from io import BytesIO
from pathlib import Path
import hashlib

from PIL import Image, UnidentifiedImageError

from encoder import load_model, encode_images
from vector_store import MilvusSearchWorker

IMAGE_DIR = Path(__file__).resolve().parent.parent / "downloads"
BATCH_SIZE = 16
VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def calculate_hash(image_path):
    return hashlib.sha256(Path(image_path).read_bytes()).hexdigest()


def discover_images(image_dir=IMAGE_DIR):
    return sorted(
        path for path in Path(image_dir).rglob("*")
        if path.is_file() and path.suffix.lower() in VALID_EXTENSIONS
    )


def read_image(image_path):
    """Use the same bytes for the hash and CLIP pixels."""
    data = Path(image_path).read_bytes()
    with Image.open(BytesIO(data)) as source:
        pixels = source.convert("RGB")
        pixels.load()
    return hashlib.sha256(data).hexdigest(), pixels


def generate_records(candidates, model, processor):
    """Return embeddings and count encoding failures; candidates are (path, hash, pixels)."""
    records = []
    failed = 0
    for start in range(0, len(candidates), BATCH_SIZE):
        batch = candidates[start:start + BATCH_SIZE]
        try:
            embeddings = encode_images([pixels for _, _, pixels in batch], model, processor)
            if len(embeddings) != len(batch):
                raise ValueError("CLIP returned the wrong number of embeddings")
            pairs = zip(batch, embeddings)
        except Exception:
            # One problematic image should not block the other images in its batch.
            pairs = []
            for candidate in batch:
                try:
                    embedding = encode_images([candidate[2]], model, processor)
                    if len(embedding) != 1:
                        raise ValueError("CLIP returned the wrong number of embeddings")
                    pairs.append((candidate, embedding[0]))
                except Exception as error:
                    failed += 1
                    print(f"Could not encode {candidate[0]}: {error}")
        for (path, image_hash, _), embedding in pairs:
            records.append({
                "image_path": path,
                "image_hash": image_hash,
                "embedding": embedding.tolist(),
            })
    return records, failed


def index_new_images(vector_store, model=None, processor=None, image_dir=IMAGE_DIR):
    image_dir = Path(image_dir)
    images = discover_images(image_dir)
    indexed = vector_store.get_indexed_records()
    candidates = []
    current = {}
    failed = 0
    for image_path in images:
        relative_path = image_path.relative_to(image_dir).as_posix()
        try:
            image_hash, pixels = read_image(image_path)
        except (OSError, ValueError, UnidentifiedImageError) as error:
            failed += 1
            print(f"Could not read {image_path}: {error}")
            continue
        current[relative_path] = image_hash
        candidates.append((relative_path, image_hash, pixels))

    stale_ids = [
        row["id"] for row in indexed
        if current.get(row.get("image_path")) != row.get("image_hash")
    ]
    if stale_ids:
        vector_store.delete_records(stale_ids)

    indexed_hashes = {
        row["image_hash"] for row in indexed
        if row["id"] not in stale_ids and row.get("image_hash")
    }
    known_hashes = set(indexed_hashes)
    new_candidates = []
    skipped = 0
    for candidate in candidates:
        if candidate[1] in known_hashes:
            skipped += 1
        else:
            known_hashes.add(candidate[1])
            new_candidates.append(candidate)

    summary = {
        "discovered": len(images),
        "existing_hashes": len(indexed_hashes),
        "skipped": skipped,
        "failed": failed,
        "inserted": 0,
        "removed_stale": len(stale_ids),
    }
    if new_candidates:
        if model is None or processor is None:
            model, processor = load_model()
        records, encoding_failures = generate_records(new_candidates, model, processor)
        summary["failed"] += encoding_failures
        if records:
            result = vector_store.insert(records)
            summary["inserted"] = int(result["insert_count"])
    return summary


def main():
    with MilvusSearchWorker(create_if_missing=True) as vector_store:
        summary = index_new_images(vector_store)
    for key, value in summary.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
