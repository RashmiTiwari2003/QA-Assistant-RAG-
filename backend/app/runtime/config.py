import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]  # backend/
PROJECT_DIR = BASE_DIR.parent

load_dotenv(BASE_DIR / ".env")

SYSTEM_DEFAULT_LLM = {
    "provider": "ollama",
    "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    "model": os.getenv("LLM_MODEL", "qwen3.5:4b"),
    "temperature": float(os.getenv("LLM_TEMPERATURE", "0")),
    "num_ctx": int(os.getenv("LLM_NUM_CTX", "8192")),
}

EMBEDDING_CONFIG = {
    "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    "model": os.getenv("EMBEDDING_MODEL", "nomic-embed-text"),
    "document_prefix": "search_document: ",  # nomic-embed-text task prefixes
    "query_prefix": "search_query: ",
    "batch_size": 32,
}

KNOWLEDGE_BASE = {
    "files": [PROJECT_DIR / "knowledge_base" / "acme_employee_handbook.md"],
    "cache_dir": BASE_DIR / "data",  # cached embeddings
}

CHUNKING_SETTINGS = {
    "max_chunk_words": 300,  # longer sections are split on paragraph boundaries
    "min_chunk_words": 12,  # shorter chunks (e.g. one-line section intros) are dropped
}

RETRIEVAL_SETTINGS = {
    "top_k": int(os.getenv("TOP_K", "5")),
    "rrf_k": 60,  # reciprocal rank fusion constant
    # Relevance gate: below this cosine similarity, answer "not found" without calling the LLM
    "similarity_threshold": float(os.getenv("SIMILARITY_THRESHOLD", "0.55")),
}

API_SETTINGS = {
    "cors_allowed_origins": os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5174").split(","),
}
