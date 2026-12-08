import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import io

import collect_dataset
from collect_dataset import COLLECTION_CLASSES, class_count, collect_class
from dataset_summary import load_manifest_summary


class DatasetToolsTests(unittest.TestCase):

    def test_collect_class_reads_structured_download_result(self):
        result = {
            "requestedClass": "Golden retriever",
            "resultsFound": 3,
            "downloaded": 2,
            "existing": 0,
            "failed": 1,
            "associationsAdded": 2,
            "associationsAlreadyPresent": 0,
        }
        with patch.object(collect_dataset, "download_images", return_value=result) as request:
            counts, message = collect_class("http://localhost:8080", "Golden retriever", 3, 10)
        self.assertEqual(2, counts["downloaded"])
        self.assertEqual(1, counts["failed"])
        self.assertIn("3 Openverse results", message)
        request.assert_called_once_with("Golden retriever", 3,
            base_url="http://localhost:8080", timeout=(5, 10))

    def test_default_collection_plan_has_twenty_distinct_classes(self):
        self.assertEqual(20, len(COLLECTION_CLASSES))
        self.assertEqual(20, len({name.casefold() for name in COLLECTION_CLASSES}))

    def test_resume_skips_complete_class_and_continues_after_failure(self):
        summary = {"class_counts": {"Elephant": 3}}
        arguments = [
            "collect_dataset.py", "--limit", "3",
            "--class-name", "Elephant", "--class-name", "Cat",
        ]
        with patch.object(collect_dataset.sys, "argv", arguments), \
             patch.object(collect_dataset, "load_manifest_summary", return_value=summary), \
             patch.object(collect_dataset, "collect_class", side_effect=ValueError("upstream 504")) as request, \
             patch.object(collect_dataset, "print_summary"), \
             patch("sys.stdout", new_callable=io.StringIO) as output:
            with self.assertRaises(SystemExit) as exit_status:
                collect_dataset.main()

        self.assertEqual(1, exit_status.exception.code)
        request.assert_called_once()
        self.assertEqual("Cat", request.call_args.args[1])
        self.assertIn("Elephant: successful (3/3)", output.getvalue())
        self.assertIn("Cat: failed (0/3)", output.getvalue())

    def test_class_count_matches_case_insensitively(self):
        summary = {"class_counts": {"golden retriever": 2}}
        self.assertEqual(2, class_count(summary, "Golden retriever"))

    def test_failed_class_does_not_stop_next_class(self):
        empty = {"class_counts": {}}
        complete = {"class_counts": {"Cat": 3}}
        arguments = [
            "collect_dataset.py", "--limit", "3", "--delay-seconds", "1",
            "--class-name", "Elephant", "--class-name", "Cat",
        ]
        response = ({"downloaded": 3, "reused": 0, "failed": 0,
                     "added": 3, "present": 0}, "downloaded")
        with patch.object(collect_dataset.sys, "argv", arguments), \
             patch.object(collect_dataset, "load_manifest_summary",
                          side_effect=[empty, empty, empty, complete, complete]), \
             patch.object(collect_dataset, "collect_class",
                          side_effect=[ValueError("504"), response]) as request, \
             patch.object(collect_dataset.time, "sleep") as sleep, \
             patch.object(collect_dataset, "print_summary"), \
             patch("sys.stdout", new_callable=io.StringIO) as output:
            with self.assertRaises(SystemExit):
                collect_dataset.main()

        self.assertEqual(["Elephant", "Cat"],
                         [call.args[1] for call in request.call_args_list])
        sleep.assert_called_once_with(1)
        self.assertIn("Elephant: failed (0/3)", output.getvalue())
        self.assertIn("Cat: successful (3/3)", output.getvalue())

    def test_summary_distinguishes_associations_from_unique_images(self):
        with tempfile.TemporaryDirectory() as directory:
            download_dir = Path(directory)
            (download_dir / "shared.jpg").write_bytes(b"pixels")
            with (download_dir / "manifest.csv").open(
                "w", newline="", encoding="utf-8"
            ) as manifest_file:
                writer = csv.DictWriter(
                    manifest_file,
                    fieldnames=[
                        "openverse_id",
                        "relative_image_path",
                        "requested_collection_class",
                        "title",
                        "tags",
                        "creator",
                        "license",
                        "source_url",
                        "image_sha256",
                    ],
                )
                writer.writeheader()
                for class_name in ("Elephant", "Animal"):
                    writer.writerow({
                        "openverse_id": "one",
                        "relative_image_path": "shared.jpg",
                        "requested_collection_class": class_name,
                        "image_sha256": "hash-one",
                    })

            summary = load_manifest_summary(download_dir)

        self.assertEqual(2, summary["association_count"])
        self.assertEqual(1, summary["unique_image_files"])
        self.assertEqual(1, summary["multi_class_images"])
        self.assertEqual(0, summary["duplicate_association_rows"])


if __name__ == "__main__":
    unittest.main()
