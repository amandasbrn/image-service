import atexit
from pathlib import Path

import streamlit as st

from encoder import load_model, encode_text
from vector_store import MilvusSearchWorker

from image_client import (
    check_java_service,
    download_images
)

from index_images import index_new_images

IMAGE_DIR = Path(__file__).resolve().parent.parent / "downloads"


# ==========================================
# 1. Page configuration
# ==========================================

st.set_page_config(
    page_title="Semantic Image Search",
    page_icon="🔍",
    layout="wide"
)


# ==========================================
# 2. Initialise resources
# ==========================================

@st.cache_resource(show_spinner="Loading CLIP model...")
def get_clip_resources():
    return load_model()


@st.cache_resource(show_spinner="Starting search backend...")
def get_vector_store():
    worker = MilvusSearchWorker(create_if_missing=True)
    atexit.register(worker.close)
    return worker


def initialise_resources():
    model, processor = get_clip_resources()
    vector_store = get_vector_store()
    return model, processor, vector_store



# ==========================================
# Download and index images
# ==========================================

with st.sidebar:

    st.header("Image Collection")

    st.caption(
        "Download new images from Openverse "
        "and add them to the search database."
    )

    with st.form("download_form"):

        download_query = st.text_input(
            "Openverse search keyword",
            placeholder="Golden retriever"
        )

        download_limit = st.number_input(
            "Number of images",
            min_value=1,
            max_value=20,
            value=5
        )

        download_button = st.form_submit_button(
            "Download & Index"
        )

    if download_button:

        if not download_query.strip():
            st.warning("Please enter a keyword.")

        else:

            try:

                with st.spinner("Connecting to Java..."):
                    check_java_service()

                with st.spinner("Downloading images..."):

                    download_result = download_images(
                        download_query.strip(),
                        int(download_limit)
                    )

                st.info(
                    f"{download_result['requestedClass']}: "
                    f"{download_result['downloaded']} downloaded, "
                    f"{download_result['existing']} existing, "
                    f"{download_result['failed']} failed "
                    f"from {download_result['resultsFound']} results."
                )

                with st.spinner("Indexing new images..."):

                    model, processor = get_clip_resources()

                    vector_store = get_vector_store()

                    summary = index_new_images(
                        vector_store,
                        model,
                        processor
                    )

                st.metric(
                    "New images indexed",
                    summary["inserted"]
                )

                st.metric(
                    "Previously indexed or duplicate",
                    summary["skipped"]
                )

                st.metric("Unreadable or failed images", summary["failed"])
                if summary["removed_stale"]:
                    st.info(f"Removed {summary['removed_stale']} outdated search records.")

                if summary["inserted"] > 0:
                    st.success(
                        "New images are ready to search!"
                    )
                else:
                    st.info("No new images to index.")

            except Exception as e:
                st.error(f"Download or indexing failed: {e}")


# ==========================================
# 3. Semantic search
# ==========================================

def search_images(query, top_k):

    model, processor, vector_store = initialise_resources()

    text_features = encode_text(
        query, model, processor
    )

    results = vector_store.search(text_features, top_k=top_k)

    return results


# ==========================================
# 4. User interface
# ==========================================

st.title("Semantic Image Search")

st.write(
    "Find images using natural language, "
    "powered by CLIP and Milvus."
)

with st.form("search_form"):

    query = st.text_input(
        "Describe the image you're looking for",
        placeholder="An elephant standing on grass"
    )

    top_k = st.slider(
        "Number of results",
        min_value=1,
        max_value=10,
        value=3
    )

    search_button = st.form_submit_button(
        "Search images"
    )


# ==========================================
# 5. Execute search
# ==========================================

if search_button:

    st.session_state.pop("results", None)

    if not query.strip():

        st.warning("Please enter a search query.")

    else:

        try:

            with st.spinner("Searching for relevant images..."):

                results = search_images(
                    query.strip(), top_k
                )

                st.session_state["results"] = results
                st.session_state["last_query"] = query.strip()

        except Exception as e:

            st.error(f"Search failed: {e}")


# ==========================================
# 6. Display results
# ==========================================

if "results" in st.session_state:

    results = st.session_state["results"]
    last_query = st.session_state["last_query"]

    st.divider()

    st.subheader("Search results")

    st.caption(
        f'{len(results)} results for "{last_query}"'
    )

    if not results:

        st.info("No images found.")

    else:

        cols = st.columns(3)

        for rank, hit in enumerate(results, start=1):

            image_path = (
                IMAGE_DIR / hit["entity"]["image_path"]
            )

            score = hit["distance"]

            with cols[(rank - 1) % 3]:

                if image_path.is_file():

                    st.image(str(image_path))

                    st.markdown(f"**Rank {rank}**")

                    st.caption(
                        f"Cosine similarity: {score:.4f}"
                    )

                else:

                    st.warning(
                        f"Image not found: {image_path.name}"
                    )
