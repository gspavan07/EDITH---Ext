import os
import numpy as np
import faiss
from functools import lru_cache
from sentence_transformers import SentenceTransformer

os.environ["TOKENIZERS_PARALLELISM"] = "false"

# Load once at startup
_model = SentenceTransformer("intfloat/e5-large-v2")


@lru_cache(maxsize=128)
def get_embeddings(texts: tuple) -> np.ndarray:
    """Generate embeddings for a tuple of texts (cached by content)."""
    return _model.encode(list(texts), convert_to_tensor=False, show_progress_bar=False)


def build_faiss_index(embeddings: np.ndarray) -> faiss.IndexFlatL2:
    """Build an L2 FAISS index from a numpy array of embeddings."""
    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(np.array(embeddings, dtype=np.float32))
    return index
