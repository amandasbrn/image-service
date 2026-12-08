import unittest

from evaluate_search import build_reference_labels, calculate_metrics


class EvaluationMetricTests(unittest.TestCase):
    def test_all_results_are_relevant(self):
        relevant = {"a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg"}
        metrics = calculate_metrics(
            ["a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg"],
            relevant,
        )
        self.assertEqual(1.0, metrics["precision_at_1"])
        self.assertEqual(1.0, metrics["precision_at_3"])
        self.assertEqual(1.0, metrics["precision_at_5"])
        self.assertEqual(1.0, metrics["recall_at_5"])

    def test_partially_relevant_results(self):
        relevant = {"a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg"}
        metrics = calculate_metrics(
            ["a.jpg", "x.jpg", "b.jpg", "y.jpg", "z.jpg"],
            relevant,
        )
        self.assertEqual(1.0, metrics["precision_at_1"])
        self.assertAlmostEqual(2 / 3, metrics["precision_at_3"])
        self.assertEqual(0.4, metrics["precision_at_5"])
        self.assertEqual(0.4, metrics["recall_at_5"])

    def test_no_results_are_relevant(self):
        metrics = calculate_metrics(
            ["x.jpg", "y.jpg", "z.jpg"],
            {"a.jpg", "b.jpg"},
        )
        self.assertEqual(0.0, metrics["precision_at_1"])
        self.assertEqual(0.0, metrics["precision_at_3"])
        self.assertEqual(0.0, metrics["precision_at_5"])
        self.assertEqual(0.0, metrics["recall_at_5"])

    def test_fewer_results_use_fixed_k_denominator(self):
        metrics = calculate_metrics(
            ["a.jpg", "b.jpg"],
            {"a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg"},
        )
        self.assertEqual(1.0, metrics["precision_at_1"])
        self.assertAlmostEqual(2 / 3, metrics["precision_at_3"])
        self.assertEqual(0.4, metrics["precision_at_5"])
        self.assertEqual(0.4, metrics["recall_at_5"])

    def test_one_path_can_be_relevant_to_multiple_classes(self):
        rows = [
            {
                "relative_image_path": "shared.jpg",
                "requested_collection_class": "Cat",
            },
            {
                "relative_image_path": "shared.jpg",
                "requested_collection_class": "Golden retriever",
            },
        ]
        paths_by_class, classes_by_path = build_reference_labels(rows)
        self.assertEqual({"shared.jpg"}, paths_by_class["Cat"])
        self.assertEqual({"shared.jpg"}, paths_by_class["Golden retriever"])
        self.assertEqual(
            {"Cat", "Golden retriever"},
            classes_by_path["shared.jpg"],
        )


if __name__ == "__main__":
    unittest.main()
