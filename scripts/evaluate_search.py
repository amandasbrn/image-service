#!/usr/bin/env python3
"""Evaluate CLIP/Milvus retrieval using manifest associations as weak labels."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
import sys
import time

from dataset_summary import ensure_milvus_unlocked


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOWNLOAD_DIR = PROJECT_ROOT / "downloads"
MANIFEST_PATH = DOWNLOAD_DIR / "manifest.csv"
SEARCH_SERVICE_DIR = PROJECT_ROOT / "search-service"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "evaluation-results"
PRECISION_CUTOFFS = (1, 3, 5)
NATURAL_LANGUAGE_QUERIES = [
    "An animal with a long trunk",
    "A vehicle powered by pedalling",
    "A wooden musical instrument with strings",
    "Water flowing down a cliff",
    "A landscape covered in snow",
    "A black and white bird that cannot fly",
    "Food topped with melted cheese",
    "A furry animal with golden hair",
    "Japanese food made with rice",
    "A vehicle travelling through the sky",
]
REQUIRED_MANIFEST_COLUMNS = {
    "relative_image_path",
    "requested_collection_class",
    "image_sha256",
}


def calculate_metrics(retrieved_paths, relevant_paths):
    """Calculate fixed-cutoff precision and recall from ranked path strings.

    Precision@K always divides by K. If Milvus returns fewer than K results,
    the missing ranks count as non-relevant. Duplicate paths cannot add hits.
    """
    retrieved_paths = list(retrieved_paths)
    relevant_paths = set(relevant_paths)
    metrics = {}
    for cutoff in PRECISION_CUTOFFS:
        hits = len(set(retrieved_paths[:cutoff]).intersection(relevant_paths))
        metrics[f"precision_at_{cutoff}"] = hits / cutoff

    hits_at_five = len(set(retrieved_paths[:5]).intersection(relevant_paths))
    metrics["recall_at_5"] = (
        hits_at_five / len(relevant_paths) if relevant_paths else 0.0
    )
    return metrics


def build_reference_labels(rows):
    """Build path sets without collapsing legitimate multi-class associations."""
    paths_by_class = defaultdict(set)
    classes_by_path = defaultdict(set)
    for row in rows:
        class_name = row["requested_collection_class"].strip()
        relative_path = Path(row["relative_image_path"]).as_posix()
        if class_name and relative_path:
            paths_by_class[class_name].add(relative_path)
            classes_by_path[relative_path].add(class_name)
    return dict(paths_by_class), dict(classes_by_path)


def load_manifest(manifest_path):
    with Path(manifest_path).open(newline="", encoding="utf-8") as manifest_file:
        reader = csv.DictReader(manifest_file)
        missing = REQUIRED_MANIFEST_COLUMNS.difference(reader.fieldnames or [])
        if missing:
            raise ValueError(
                "Manifest is missing required columns: " + ", ".join(sorted(missing))
            )
        rows = list(reader)

    for row in rows:
        relative_path = Path(row["relative_image_path"])
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise ValueError(
                f"Manifest contains an invalid relative path: {relative_path}"
            )
    return rows


def validate_references(manifest_rows, indexed_records, download_dir):
    indexed_by_path = defaultdict(list)
    for record in indexed_records:
        path = record.get("image_path")
        if path:
            indexed_by_path[path].append(record)

    manifest_paths = {row["relative_image_path"] for row in manifest_rows}
    valid_indexed_paths = set()
    validation_rows = []
    missing_local_paths = set()
    missing_index_paths = set()
    hash_mismatch_paths = set()

    for row in manifest_rows:
        path = row["relative_image_path"]
        expected_hash = row["image_sha256"]
        local_exists = (Path(download_dir) / path).is_file()
        indexed = indexed_by_path.get(path, [])
        indexed_hashes = {record.get("image_hash", "") for record in indexed}

        if not local_exists:
            status = "missing_local_file"
            missing_local_paths.add(path)
        elif not indexed:
            status = "missing_from_index"
            missing_index_paths.add(path)
        elif expected_hash and expected_hash not in indexed_hashes:
            status = "indexed_hash_mismatch"
            hash_mismatch_paths.add(path)
        else:
            status = "valid_reference"
            valid_indexed_paths.add(path)

        validation_rows.append({
            "record_type": "manifest_association",
            "relative_image_path": path,
            "requested_collection_class": row["requested_collection_class"],
            "manifest_hash": expected_hash,
            "indexed_hashes": " | ".join(sorted(indexed_hashes)),
            "local_file_exists": str(local_exists).lower(),
            "status": status,
        })

    untracked_index_paths = set(indexed_by_path).difference(manifest_paths)
    indexed_hashes = [
        record["image_hash"] for record in indexed_records
        if record.get("image_hash")
    ]
    for path in sorted(untracked_index_paths):
        validation_rows.append({
            "record_type": "index_only",
            "relative_image_path": path,
            "requested_collection_class": "",
            "manifest_hash": "",
            "indexed_hashes": " | ".join(sorted(
                record.get("image_hash", "") for record in indexed_by_path[path]
            )),
            "local_file_exists": str((Path(download_dir) / path).is_file()).lower(),
            "status": "indexed_not_in_manifest",
        })

    summary = {
        "manifest_associations": len(manifest_rows),
        "manifest_unique_paths": len(manifest_paths),
        "indexed_records": len(indexed_records),
        "indexed_unique_paths": len(indexed_by_path),
        "indexed_unique_hashes": len(set(indexed_hashes)),
        "valid_indexed_paths": len(valid_indexed_paths),
        "missing_local_paths": len(missing_local_paths),
        "missing_index_paths": len(missing_index_paths),
        "hash_mismatch_paths": len(hash_mismatch_paths),
        "untracked_index_paths": len(untracked_index_paths),
        "duplicate_index_paths": sum(
            len(records) - 1 for records in indexed_by_path.values()
            if len(records) > 1
        ),
        "duplicate_index_hashes": len(indexed_hashes) - len(set(indexed_hashes)),
    }
    return validation_rows, summary, valid_indexed_paths


def extract_hits(raw_hits):
    hits = []
    for raw_hit in raw_hits:
        path = (raw_hit.get("entity") or {}).get("image_path")
        if not path:
            raise ValueError(f"Milvus result has no image_path: {raw_hit}")
        hits.append({
            "relative_image_path": path,
            "cosine_similarity": float(raw_hit["distance"]),
        })
    return hits


def run_query(query, top_k, model, processor, vector_store, encode_text):
    total_start = time.perf_counter()
    encoding_start = time.perf_counter()
    text_features = encode_text(query, model, processor)
    encoding_seconds = time.perf_counter() - encoding_start

    retrieval_start = time.perf_counter()
    raw_hits = vector_store.search(text_features, top_k=top_k)
    retrieval_seconds = time.perf_counter() - retrieval_start
    total_seconds = time.perf_counter() - total_start
    return extract_hits(raw_hits), {
        "encoding_ms": encoding_seconds * 1000,
        "retrieval_ms": retrieval_seconds * 1000,
        "warm_search_latency_ms": total_seconds * 1000,
    }


def write_csv(path, fieldnames, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def average_metric_rows(rows):
    return {
        metric: mean(row[metric] for row in rows)
        for metric in (
            "precision_at_1",
            "precision_at_3",
            "precision_at_5",
            "recall_at_5",
        )
    }


def performance_rows(model_seconds, milvus_seconds, timings):
    encoding = [row["encoding_ms"] for row in timings]
    retrieval = [row["retrieval_ms"] for row in timings]
    warm = [row["warm_search_latency_ms"] for row in timings]
    return [
        {"metric": "model_initialization", "value": model_seconds,
         "unit": "seconds", "sample_count": 1},
        {"metric": "milvus_initialization", "value": milvus_seconds,
         "unit": "seconds", "sample_count": 1},
        {"metric": "text_encoding_mean", "value": mean(encoding),
         "unit": "milliseconds", "sample_count": len(encoding)},
        {"metric": "text_encoding_median", "value": median(encoding),
         "unit": "milliseconds", "sample_count": len(encoding)},
        {"metric": "vector_retrieval_mean", "value": mean(retrieval),
         "unit": "milliseconds", "sample_count": len(retrieval)},
        {"metric": "vector_retrieval_median", "value": median(retrieval),
         "unit": "milliseconds", "sample_count": len(retrieval)},
        {"metric": "warm_search_latency_mean", "value": mean(warm),
         "unit": "milliseconds", "sample_count": len(warm)},
        {"metric": "warm_search_latency_median", "value": median(warm),
         "unit": "milliseconds", "sample_count": len(warm)},
    ]


def run_evaluation(manifest_path, output_dir):
    ensure_milvus_unlocked()
    manifest_rows = load_manifest(manifest_path)
    paths_by_class, classes_by_path = build_reference_labels(manifest_rows)
    if not paths_by_class:
        raise ValueError("Manifest contains no class associations to evaluate")

    sys.path.insert(0, str(SEARCH_SERVICE_DIR))
    from encoder import encode_text, load_model
    from vector_store import MilvusSearchWorker

    model_start = time.perf_counter()
    model, processor = load_model()
    model_seconds = time.perf_counter() - model_start

    milvus_start = time.perf_counter()
    vector_store = MilvusSearchWorker()
    milvus_seconds = time.perf_counter() - milvus_start

    try:
        indexed_records = vector_store.get_indexed_records()
        validation_rows, validation_summary, valid_indexed_paths = validate_references(
            manifest_rows, indexed_records, DOWNLOAD_DIR
        )

        # Exclude this first request from latency statistics so measured searches
        # represent an already initialized (warm) pipeline.
        run_query(
            "warm up semantic image search",
            5,
            model,
            processor,
            vector_store,
            encode_text,
        )

        class_rows = []
        class_ranked_rows = []
        timing_rows = []
        for class_name in sorted(paths_by_class, key=str.casefold):
            relevant = paths_by_class[class_name]
            hits, timing = run_query(
                class_name, 5, model, processor, vector_store, encode_text
            )
            retrieved_paths = [hit["relative_image_path"] for hit in hits]
            metrics = calculate_metrics(retrieved_paths, relevant)
            class_rows.append({
                "row_type": "class",
                "query": class_name,
                "manifest_relevant_count": len(relevant),
                "indexed_reference_count": len(relevant.intersection(valid_indexed_paths)),
                "missing_reference_count": len(relevant.difference(valid_indexed_paths)),
                "retrieved_count": len(hits),
                **metrics,
            })
            timing_rows.append({"query_type": "class", "query": class_name, **timing})
            for rank, hit in enumerate(hits, start=1):
                path = hit["relative_image_path"]
                class_ranked_rows.append({
                    "query": class_name,
                    "rank": rank,
                    "relative_image_path": path,
                    "cosine_similarity": hit["cosine_similarity"],
                    "relevant_by_manifest": str(path in relevant).lower(),
                    "manifest_classes": " | ".join(sorted(classes_by_path.get(path, []))),
                })

        macro = average_metric_rows(class_rows)
        class_rows.append({
            "row_type": "macro_average",
            "query": "MACRO_AVERAGE",
            "manifest_relevant_count": "",
            "indexed_reference_count": "",
            "missing_reference_count": "",
            "retrieved_count": "",
            **macro,
        })

        natural_rows = []
        for query in NATURAL_LANGUAGE_QUERIES:
            hits, timing = run_query(
                query, 3, model, processor, vector_store, encode_text
            )
            timing_rows.append({"query_type": "natural_language", "query": query, **timing})
            for rank, hit in enumerate(hits, start=1):
                natural_rows.append({
                    "query": query,
                    "rank": rank,
                    "relative_image_path": hit["relative_image_path"],
                    "cosine_similarity": hit["cosine_similarity"],
                })
    finally:
        vector_store.close()

    output_dir = Path(output_dir)
    write_csv(
        output_dir / "class_metrics.csv",
        [
            "row_type", "query", "manifest_relevant_count",
            "indexed_reference_count", "missing_reference_count",
            "retrieved_count", "precision_at_1", "precision_at_3",
            "precision_at_5", "recall_at_5",
        ],
        class_rows,
    )
    write_csv(
        output_dir / "class_ranked_results.csv",
        [
            "query", "rank", "relative_image_path", "cosine_similarity",
            "relevant_by_manifest", "manifest_classes",
        ],
        class_ranked_rows,
    )
    write_csv(
        output_dir / "natural_language_results.csv",
        ["query", "rank", "relative_image_path", "cosine_similarity"],
        natural_rows,
    )
    write_csv(
        output_dir / "dataset_validation.csv",
        [
            "record_type", "relative_image_path",
            "requested_collection_class", "manifest_hash", "indexed_hashes",
            "local_file_exists", "status",
        ],
        validation_rows,
    )
    write_csv(
        output_dir / "query_timings.csv",
        [
            "query_type", "query", "encoding_ms", "retrieval_ms",
            "warm_search_latency_ms",
        ],
        timing_rows,
    )
    performance = performance_rows(model_seconds, milvus_seconds, timing_rows)
    write_csv(
        output_dir / "performance_summary.csv",
        ["metric", "value", "unit", "sample_count"],
        performance,
    )

    print("Class retrieval metrics:")
    for row in class_rows[:-1]:
        print(
            f"  {row['query']}: P@1={row['precision_at_1']:.3f}, "
            f"P@3={row['precision_at_3']:.3f}, "
            f"P@5={row['precision_at_5']:.3f}, "
            f"R@5={row['recall_at_5']:.3f}"
        )
    print(
        f"  MACRO: P@1={macro['precision_at_1']:.3f}, "
        f"P@3={macro['precision_at_3']:.3f}, "
        f"P@5={macro['precision_at_5']:.3f}, "
        f"R@5={macro['recall_at_5']:.3f}"
    )

    print("\nDataset/index validation:")
    for name, value in validation_summary.items():
        print(f"  {name}: {value}")

    print("\nPerformance (warm retrieval pipeline, not browser/UI time):")
    for row in performance:
        print(f"  {row['metric']}: {row['value']:.3f} {row['unit']}")

    print(f"\nCSV files written to: {output_dir}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    run_evaluation(args.manifest, args.output_dir)


if __name__ == "__main__":
    main()
