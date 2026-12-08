import atexit
from pathlib import Path

import streamlit as st

from encoder import load_model, encode_text
from vector_store import MilvusSearchWorker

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
    worker = MilvusSearchWorker()
    atexit.register(worker.close)
    return worker


def initialise_resources():
    model, processor = get_clip_resources()
    vector_store = get_vector_store()
    return model, processor, vector_store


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
