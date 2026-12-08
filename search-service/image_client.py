import os
import requests

JAVA_API_URL = os.getenv(
    "JAVA_API_URL",
    "http://localhost:8080"
).rstrip("/")


def check_java_service():
    response = requests.get(
        f"{JAVA_API_URL}/status",
        timeout=5
    )

    response.raise_for_status()

    return response.text


def download_images(query, limit=5):
    response = requests.post(
        f"{JAVA_API_URL}/test-download",
        params={
            "query": query,
            "limit": limit
        },
        timeout=(5, 900)
    )

    response.raise_for_status()

    return response.text
