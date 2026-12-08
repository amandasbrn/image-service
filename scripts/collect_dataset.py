#!/usr/bin/env python3
"""Collect the assessment dataset sequentially through the Java endpoint."""

import argparse
from pathlib import Path
import sys
import time

import requests

from dataset_summary import load_manifest_summary, print_summary

SEARCH_SERVICE_DIR = Path(__file__).resolve().parent.parent / "search-service"
sys.path.insert(0, str(SEARCH_SERVICE_DIR))
from image_client import JAVA_API_URL, download_images


COLLECTION_CLASSES = [
    "Elephant",
    "Golden retriever",
    "Cat",
    "Penguin",
    "Butterfly",
    "Sports car",
    "Bicycle",
    "Airplane",
    "Train",
    "Snowy mountain",
    "Waterfall",
    "Beach",
    "Desert",
    "Pizza",
    "Sushi",
    "Strawberry",
    "Coffee cup",
    "Chair",
    "Laptop",
    "Guitar",
]


def class_count(summary, class_name):
    return sum(
        count for name, count in summary["class_counts"].items()
        if name.casefold() == class_name.casefold()
    )


def parse_class_limits(parser, overrides):
    limits = {}
    canonical = {name.casefold(): name for name in COLLECTION_CLASSES}
    for override in overrides:
        name, separator, value = override.rpartition("=")
        class_name = canonical.get(name.strip().casefold())
        if not separator or class_name is None or not value.isdigit():
            parser.error(f"Invalid --class-limit {override!r}; use 'Class name=3' (or 4–5)")
        limit = int(value)
        if not 1 <= limit <= 20:
            parser.error("Class limits must be between 1 and 20")
        limits[class_name] = limit
    return limits


def collect_class(base_url, class_name, limit, timeout):
    result = download_images(
        class_name,
        limit,
        base_url=base_url,
        timeout=(5, timeout),
    )

    fields = {
        "downloaded": "downloaded",
        "existing": "reused",
        "failed": "failed",
        "associationsAdded": "added",
        "associationsAlreadyPresent": "present",
    }
    try:
        counts = {name: int(result[key]) for key, name in fields.items()}
        message = (
            f"{result['requestedClass']}: {counts['downloaded']} downloaded, "
            f"{counts['reused']} existing, {counts['failed']} failed "
            f"from {result['resultsFound']} Openverse results"
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Unexpected Java response: {result}") from error
    return counts, message


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=JAVA_API_URL)
    parser.add_argument("--limit", type=int, default=5,
                        help="Target images per class (default: 5; start with 3–5).")
    parser.add_argument(
        "--class-limit", action="append", default=[],
        help="Override one class target, e.g. 'Golden retriever=3'; repeat as needed.",
    )
    parser.add_argument("--delay-seconds", type=float, default=2.0)
    parser.add_argument("--timeout-seconds", type=float, default=900.0)
    parser.add_argument(
        "--class-name",
        action="append",
        dest="class_names",
        help="Collect only this class; repeat for more classes.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the sequential plan without calling Java.",
    )
    args = parser.parse_args()

    if not 1 <= args.limit <= 20:
        parser.error("--limit must be between 1 and 20")
    if args.delay_seconds < 1.0:
        parser.error("--delay-seconds must be at least 1.0")

    canonical = {name.casefold(): name for name in COLLECTION_CLASSES}
    class_names = []
    for requested in args.class_names or COLLECTION_CLASSES:
        class_name = canonical.get(requested.strip().casefold())
        if class_name is None:
            parser.error(f"Unknown class {requested!r}; choose from the 20 listed classes")
        if class_name not in class_names:
            class_names.append(class_name)
    limits = parse_class_limits(parser, args.class_limit)
    unused = set(limits).difference(class_names)
    if unused:
        parser.error("--class-limit was supplied for an unselected class: "
                     + ", ".join(sorted(unused)))

    initial_summary = load_manifest_summary()
    print(f"Classes scheduled: {len(class_names)}")
    for index, class_name in enumerate(class_names, start=1):
        print(f"  {index:2d}. {class_name}: "
              f"{class_count(initial_summary, class_name)}/{limits.get(class_name, args.limit)}")

    if args.dry_run:
        return

    run_results = {}
    request_failures = {}
    requests_made = 0
    for index, class_name in enumerate(class_names, start=1):
        target = limits.get(class_name, args.limit)
        current = class_count(load_manifest_summary(), class_name)
        if current >= target:
            print(f"\n[{index}/{len(class_names)}] {class_name}: already complete "
                  f"({current}/{target}); skipping")
            continue

        if requests_made:
            time.sleep(args.delay_seconds)
        requests_made += 1
        print(f"\n[{index}/{len(class_names)}] Collecting {class_name} "
              f"({current}/{target})...")
        try:
            counts, message = collect_class(
                args.base_url,
                class_name,
                target,
                args.timeout_seconds,
            )
            run_results[class_name] = counts
            print(message)
        except (requests.RequestException, ValueError) as error:
            request_failures[class_name] = str(error)
            print(f"Request failed: {error}")

    final_summary = load_manifest_summary()
    print("\nClass status (manifest-backed files / target):")
    incomplete = []
    for class_name in class_names:
        target = limits.get(class_name, args.limit)
        current = class_count(final_summary, class_name)
        status = "successful" if current >= target else (
            "failed" if current == 0 else "incomplete"
        )
        print(f"  {class_name}: {status} ({current}/{target})")
        if current < target:
            incomplete.append(class_name)
        if class_name in run_results:
            counts = run_results[class_name]
            print(
                f"    This run: downloaded={counts['downloaded']}, "
                f"reused={counts['reused']}, image_failures={counts['failed']}"
            )
        if class_name in request_failures:
            print(f"    Request failed: {request_failures[class_name]}")

    print(f"Endpoint request failures: {len(request_failures)}")
    print(f"Individual image failures reported by Java: {sum(r['failed'] for r in run_results.values())}")
    print("\nCurrent dataset state:")
    print_summary(final_summary)

    if incomplete:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
