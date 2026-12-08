import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from index_images import calculate_hash, index_new_images


class FakeEmbedding:
    def tolist(self):
        return [0.0] * 512


class FakeVectorStore:
    def __init__(self, records=()):
        self.records = list(records)
        self.insert_calls = []
        self.deleted = []

    def get_indexed_records(self):
        return self.records

    def delete_records(self, ids):
        self.deleted.extend(ids)

    def insert(self, records):
        self.insert_calls.extend(records)
        return {"insert_count": len(records)}


class IndexImagesTests(unittest.TestCase):
    def test_corrupt_image_does_not_block_valid_image(self):
        with tempfile.TemporaryDirectory() as directory:
            image_dir = Path(directory)
            Image.new("RGB", (2, 2), "blue").save(image_dir / "valid.jpg")
            (image_dir / "broken.jpg").write_bytes(b"not an image")
            store = FakeVectorStore()
            with patch("index_images.encode_images", return_value=[FakeEmbedding()]):
                summary = index_new_images(store, object(), object(), image_dir)

        self.assertEqual(2, summary["discovered"])
        self.assertEqual(1, summary["failed"])
        self.assertEqual(1, summary["inserted"])
        self.assertEqual(0, summary["skipped"])
        self.assertEqual("valid.jpg", store.insert_calls[0]["image_path"])

    def test_duplicate_hash_is_skipped_and_path_stays_relative(self):
        with tempfile.TemporaryDirectory() as directory:
            image_dir = Path(directory)
            Image.new("RGB", (2, 2), "red").save(image_dir / "one.jpg")
            (image_dir / "two.jpg").write_bytes((image_dir / "one.jpg").read_bytes())
            store = FakeVectorStore()
            with patch("index_images.encode_images", return_value=[FakeEmbedding()]):
                summary = index_new_images(store, object(), object(), image_dir)
        self.assertEqual(1, summary["inserted"])
        self.assertEqual(1, summary["skipped"])
        self.assertEqual("one.jpg", store.insert_calls[0]["image_path"])

    def test_changed_path_removes_old_embedding(self):
        with tempfile.TemporaryDirectory() as directory:
            image_dir = Path(directory)
            image_path = image_dir / "one.jpg"
            Image.new("RGB", (2, 2), "red").save(image_path)
            old_hash = calculate_hash(image_path)
            Image.new("RGB", (2, 2), "green").save(image_path)
            store = FakeVectorStore([{"id": 12, "image_path": "one.jpg", "image_hash": old_hash}])
            with patch("index_images.encode_images", return_value=[FakeEmbedding()]):
                summary = index_new_images(store, object(), object(), image_dir)
        self.assertEqual([12], store.deleted)
        self.assertEqual(1, summary["removed_stale"])
        self.assertEqual(1, summary["inserted"])
        self.assertNotEqual(old_hash, store.insert_calls[0]["image_hash"])

    def test_existing_hash_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            image_dir = Path(directory)
            image_path = image_dir / "one.jpg"
            Image.new("RGB", (2, 2), "red").save(image_path)
            store = FakeVectorStore([{"id": 1, "image_path": "one.jpg", "image_hash": calculate_hash(image_path)}])
            with patch("index_images.encode_images") as encode:
                summary = index_new_images(store, object(), object(), image_dir)
        self.assertEqual(1, summary["skipped"])
        self.assertEqual(0, summary["inserted"])
        encode.assert_not_called()


if __name__ == "__main__":
    unittest.main()
