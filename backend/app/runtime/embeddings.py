import threading
from typing import List

import numpy as np
import ollama
from app.runtime.config import EMBEDDING_CONFIG
from app.logger import get_logger
logger = get_logger("embeddings")

_CLIENT = None
_LOCK = threading.Lock()


def get_ollama_client() -> ollama.Client:
    global _CLIENT

    if _CLIENT is None:
        with _LOCK:
            if _CLIENT is None:
                logger.info(f"Connecting to Ollama at {EMBEDDING_CONFIG['base_url']}")
                _CLIENT = ollama.Client(host=EMBEDDING_CONFIG["base_url"])

    return _CLIENT


def embed_texts(texts: List[str], is_query: bool = False) -> np.ndarray:
    """
    Embed texts with the Ollama embedding model.

    Args:
        texts: Texts to embed
        is_query: True for search queries, False for documents (sets the task prefix)

    Returns:
        L2-normalised embeddings, shape (len(texts), dim)
    """
    prefix = EMBEDDING_CONFIG["query_prefix"] if is_query else EMBEDDING_CONFIG["document_prefix"]
    batch_size = EMBEDDING_CONFIG["batch_size"]
    client = get_ollama_client()

    vectors = []
    for start in range(0, len(texts), batch_size):
        batch = [prefix + text for text in texts[start:start + batch_size]]
        response = client.embed(model=EMBEDDING_CONFIG["model"], input=batch)
        vectors.extend(response["embeddings"])

    vectors = np.asarray(vectors, dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
