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


def download_images(
    query,
    limit=5,
    base_url=JAVA_API_URL,
    timeout=(5, 900),
):
    response = requests.post(
        f"{base_url.rstrip('/')}/images/download",
        params={
            "query": query,
            "limit": limit
        },
        timeout=timeout
    )

    response.raise_for_status()

    return response.json()
