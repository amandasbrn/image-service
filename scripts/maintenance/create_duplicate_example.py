"""Maintenance-only duplicate experiment; writes a file into downloads."""

import argparse
from pathlib import Path
from PIL import Image
import hashlib
import shutil

IMAGE_DIR = Path(__file__).resolve().parent.parent / "downloads"
BATCH_SIZE = 16
VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

def calculate_hash(image_path):
    with open(image_path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def filter_unique_images(images):
    seen_hashes = set()
    unique_images = []

    for image_path in images:
        image_hash = calculate_hash(image_path)

        # 1. Check whether image_hash exists in seen_hashes
        # 2. If not, add hash to seen_hashes
        # 3. Add image_path to unique_images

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

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-create-duplicate", action="store_true", required=True)
    parser.parse_args()
    # 1. Discover images
    images = discover_images(IMAGE_DIR)

    if not images:
        print("No images are available for the duplicate experiment.")
        return

    for image_path in images:
        calc_hash = calculate_hash(image_path)
        print("File name:", image_path)
        print("Hash: ", calc_hash)

    original = Path(images[0])
    duplicate = original.with_name("test_duplicate.jpg")

    shutil.copyfile(original, duplicate)

    original_hash = calculate_hash(original)
    duplicate_hash = calculate_hash(duplicate)

    print("Original hash:", original_hash)
    print("Duplicate hash:", duplicate_hash)
    print("Are they identical?", original_hash == duplicate_hash)

    hashes = set()

    for image_path in images:
        hashes.add(calculate_hash(image_path))

    print("Total images:", len(images))
    print("Unique hashes:", len(hashes))
    print("Duplicates:", len(images) - len(hashes))

    images = discover_images()
    unique_images = filter_unique_images(images)

    print("Total images:", len(images))
    print("Unique images:", len(unique_images))
    print("Skipped duplicates:", len(images) - len(unique_images))

if __name__ == "__main__":
    main()
