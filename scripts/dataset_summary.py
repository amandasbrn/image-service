#!/usr/bin/env python3
"""Report manifest, downloaded-file, and optional Milvus index counts."""

import argparse
import csv
import fcntl
from collections import Counter, defaultdict
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOWNLOAD_DIR = PROJECT_ROOT / "downloads"
MANIFEST_PATH = DOWNLOAD_DIR / "manifest.csv"
SEARCH_SERVICE_DIR = PROJECT_ROOT / "search-service"
VALID_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
REQUIRED_COLUMNS = {
    "openverse_id",
    "relative_image_path",
    "requested_collection_class",
    "image_sha256",
}


def load_manifest_summary(download_dir=DOWNLOAD_DIR):
    download_dir = Path(download_dir)
    manifest_path = download_dir / "manifest.csv"
    rows = []

    if manifest_path.is_file():
        with manifest_path.open(newline="", encoding="utf-8") as manifest_file:
            reader = csv.DictReader(manifest_file)
            missing_columns = REQUIRED_COLUMNS.difference(reader.fieldnames or [])
            if missing_columns:
                missing = ", ".join(sorted(missing_columns))
                raise ValueError(f"Manifest is missing required columns: {missing}")
            rows = list(reader)

    valid_rows = []
    missing_files = []
    invalid_paths = []
    for row in rows:
        relative_path = Path(row["relative_image_path"])
        if relative_path.is_absolute() or ".." in relative_path.parts:
            invalid_paths.append(row["relative_image_path"])
            continue
        image_path = download_dir / relative_path
        if image_path.is_file() and image_path.stat().st_size > 0:
            valid_rows.append(row)
        else:
            missing_files.append(row["relative_image_path"])

    association_keys = [
        (
            row["openverse_id"],
            row["requested_collection_class"].strip().casefold(),
        )
        for row in rows
    ]
    class_counts = Counter(
        row["requested_collection_class"] for row in valid_rows
    )
    paths = {row["relative_image_path"] for row in valid_rows}
    hashes = {
        row["image_sha256"] for row in valid_rows if row["image_sha256"]
    }

    classes_by_image = defaultdict(set)
    paths_by_hash = defaultdict(set)
    for row in valid_rows:
        classes_by_image[row["openverse_id"]].add(
            row["requested_collection_class"].strip().casefold()
        )
        if row["image_sha256"]:
            paths_by_hash[row["image_sha256"]].add(row["relative_image_path"])

    files_on_disk = {
        path.relative_to(download_dir).as_posix()
        for path in download_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in VALID_IMAGE_EXTENSIONS
    } if download_dir.is_dir() else set()

    return {
        "manifest_path": manifest_path,
        "manifest_exists": manifest_path.is_file(),
        "class_counts": dict(sorted(class_counts.items(), key=lambda item: item[0].casefold())),
        "association_count": len(valid_rows),
        "unique_openverse_ids": len({row["openverse_id"] for row in valid_rows}),
        "unique_image_files": len(paths),
        "unique_content_hashes": len(hashes),
        "multi_class_images": sum(
            1 for classes in classes_by_image.values() if len(classes) > 1
        ),
        "duplicate_association_rows": len(association_keys) - len(set(association_keys)),
        "duplicate_content_files": sum(
            max(0, len(hash_paths) - 1) for hash_paths in paths_by_hash.values()
        ),
        "missing_manifest_files": len(missing_files),
        "invalid_manifest_paths": len(invalid_paths),
        "downloaded_files_on_disk": len(files_on_disk),
        "untracked_downloaded_files": len(files_on_disk.difference(paths)),
    }


def ensure_milvus_unlocked(search_service_dir=SEARCH_SERVICE_DIR):
    """Fail before starting a second local Milvus owner."""
    lock_path = Path(search_service_dir) / "images.db" / "LOCK"
    if lock_path.is_file():
        with lock_path.open("rb") as lock_file:
            try:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise RuntimeError(
                    "Milvus is already owned by another process. "
                    "Stop Streamlit before starting standalone Milvus work."
                ) from error
            else:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def load_index_summary():
    ensure_milvus_unlocked()

    sys.path.insert(0, str(SEARCH_SERVICE_DIR))
    from vector_store import MilvusSearchWorker

    with MilvusSearchWorker() as vector_store:
        stats = vector_store.get_stats()
        hashes = vector_store.get_existing_hashes()

    indexed_count = int(stats.get("row_count", 0))
    return {
        "indexed_count": indexed_count,
        "indexed_unique_hashes": len(hashes),
        "duplicate_embeddings": max(0, indexed_count - len(hashes)),
    }


def print_summary(summary, index_summary=None):
    print(f"Manifest: {summary['manifest_path']}")
    print(f"Actual classes collected: {len(summary['class_counts'])}")
    print(f"Successful class associations: {summary['association_count']}")
    print(f"Unique Openverse image IDs: {summary['unique_openverse_ids']}")
    print(f"Unique image files represented: {summary['unique_image_files']}")
    print(f"Unique image content hashes: {summary['unique_content_hashes']}")
    print(f"Images associated with multiple classes: {summary['multi_class_images']}")
    print(f"Duplicate manifest associations: {summary['duplicate_association_rows']}")
    print(f"Duplicate-content files: {summary['duplicate_content_files']}")
    print(f"Missing files referenced by manifest: {summary['missing_manifest_files']}")
    print(f"Invalid relative paths in manifest: {summary['invalid_manifest_paths']}")
    print(f"Downloaded image files on disk: {summary['downloaded_files_on_disk']}")
    print(f"Downloaded files without manifest metadata: {summary['untracked_downloaded_files']}")

    if index_summary is None:
        print("Actual indexed image count: not checked (use --include-indexed with Streamlit stopped)")
    else:
        print(f"Actual indexed image count: {index_summary['indexed_count']}")
        print(f"Indexed unique content hashes: {index_summary['indexed_unique_hashes']}")
        print(f"Duplicate Milvus embeddings: {index_summary['duplicate_embeddings']}")

    print("\nSuccessful associations per class:")
    if summary["class_counts"]:
        for class_name, count in summary["class_counts"].items():
            print(f"  {class_name}: {count}")
    else:
        print("  (none)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--include-indexed",
        action="store_true",
        help="Read Milvus through its isolated worker. Stop Streamlit first.",
    )
    args = parser.parse_args()

    summary = load_manifest_summary()
    try:
        index_summary = load_index_summary() if args.include_indexed else None
    except RuntimeError as error:
        print_summary(summary)
        print(f"\nIndexed count unavailable: {error}", file=sys.stderr)
        raise SystemExit(2) from error
    else:
        print_summary(summary, index_summary)


if __name__ == "__main__":
    main()
