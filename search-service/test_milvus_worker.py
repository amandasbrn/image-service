from pathlib import Path
import tempfile
import unittest

from vector_store import MilvusSearchWorker


class MilvusWorkerTests(unittest.TestCase):
    def test_fresh_database_incremental_insert_search_and_clean_shutdown(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "images.db"
            self.assertFalse(db_path.exists())
            with MilvusSearchWorker(db_path=db_path, create_if_missing=True) as worker:
                self.assertEqual([], worker.get_indexed_records())
                result = worker.insert([{
                    "image_path": "one.jpg",
                    "image_hash": "abc",
                    "embedding": [1.0] + [0.0] * 511,
                }])
                self.assertEqual(1, result["insert_count"])
                self.assertEqual({"abc"}, worker.get_existing_hashes())
                hits = worker.search([[1.0] + [0.0] * 511], top_k=1)
                self.assertEqual("one.jpg", hits[0]["entity"]["image_path"])
                self.assertEqual(1, len(worker.get_indexed_records()))
            with MilvusSearchWorker(db_path=db_path) as worker:
                self.assertEqual(1, len(worker.get_indexed_records()))
                worker.delete_records([result["ids"][0]])
                self.assertEqual([], worker.get_indexed_records())


if __name__ == "__main__":
    unittest.main()
