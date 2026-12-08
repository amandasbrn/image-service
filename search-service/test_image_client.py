import unittest
from unittest.mock import patch

import image_client


class ImageClientTests(unittest.TestCase):
    def test_download_uses_new_endpoint_and_returns_json(self):
        expected = {"requestedClass": "Golden retriever", "downloaded": 1}
        with patch("image_client.requests.post") as post:
            post.return_value.json.return_value = expected
            result = image_client.download_images("Golden retriever", 3,
                base_url="http://localhost:8080")
        self.assertEqual(expected, result)
        self.assertEqual("http://localhost:8080/images/download", post.call_args.args[0])
        self.assertEqual({"query": "Golden retriever", "limit": 3},
            post.call_args.kwargs["params"])
        post.return_value.raise_for_status.assert_called_once()


if __name__ == "__main__":
    unittest.main()
