"""
RAG Pipeline Service
Loads the knowledge base, builds a hybrid index (BM25 + embeddings) and retrieves relevant chunks
"""

import hashlib
import json
import re
import threading
from typing import List, Dict, Any, Optional

import numpy as np
from rank_bm25 import BM25Okapi
from app.runtime.config import EMBEDDING_CONFIG, KNOWLEDGE_BASE, RETRIEVAL_SETTINGS
from app.runtime.embeddings import embed_texts
from app.services.text_chunker import text_chunker
from app.logger import get_logger
logger = get_logger("rag_pipeline")

TOKEN_PATTERN = re.compile(r"[a-z0-9$]+(?:[.,'][a-z0-9]+)*")

STOPWORDS = set("""a an the and or of to in on for at by with from is are was were be been
do does did can could should would will may might must i you we our your my me it its this
that these those as if not no what which who whom how when where why there their they them
he she his her than then so such any all about into over under up out more most""".split())

# Everyday words employees use -> the handbook's own vocabulary.
# Only applied to the query side of BM25, so the handbook text is never altered.
QUERY_SYNONYMS = {
    "vacation": ["pto", "paid", "time", "off"],
    "vacations": ["pto", "paid", "time", "off"],
    "holiday": ["holidays"],
    "annual": ["pto", "year"],
    "roll": ["transfer", "next", "year"],
    "carry": ["transfer", "next", "year"],
    "forward": ["transfer"],
    "salary": ["pay", "payroll", "compensation"],
    "paid": ["pay"],
    "quit": ["resign", "resignation"],
    "fired": ["terminate", "termination"],
    "wfh": ["work", "home"],
    "remote": ["remotely", "home"],
    "maternity": ["parental"],
    "paternity": ["parental"],
    "laptop": ["equipment", "devices"],
    "phone": ["cell"],
    "reimbursed": ["reimbursement", "expenses"],
    "reimburse": ["reimbursement", "expenses"],
    "bonus": ["referral", "reward"],
    "funeral": ["bereavement"],
    "death": ["bereavement"],
}


def tokenize(text: str) -> List[str]:
    """Lowercase, split into words and drop stopwords."""
    return [token for token in TOKEN_PATTERN.findall(text.lower()) if token not in STOPWORDS]


def expand_query(tokens: List[str]) -> List[str]:
    """Add handbook vocabulary for common everyday words."""
    return tokens + [synonym for token in tokens for synonym in QUERY_SYNONYMS.get(token, [])]


class RAGPipeline:
    """
    Hybrid retrieval over the knowledge base.
    - BM25 catches exact terms ("bereavement", "jury duty")
    - Embeddings catch paraphrases ("vacation days roll over" ~ "transfer remaining PTO")
    - Reciprocal Rank Fusion (RRF) merges both rankings
    The index is built lazily on first use; embeddings are cached on disk.
    """

    def __init__(self):
        self.chunks: List[Dict[str, Any]] = []
        self.bm25: Optional[BM25Okapi] = None
        self.embeddings: Optional[np.ndarray] = None
        self._lock = threading.Lock()

    def load_knowledge_base(self) -> Dict[str, Any]:
        """
        Chunk the knowledge-base files and build the BM25 + embedding index.

        Returns:
            Dict with loading results
        """
        with self._lock:
            if self.embeddings is not None:
                return {'success': True, 'chunks': len(self.chunks), 'cached': True}

            # Step 1: Chunk the knowledge base
            logger.info("Chunking knowledge base...")
            self.chunks = text_chunker.chunk_files(KNOWLEDGE_BASE["files"])
            if not self.chunks:
                raise ValueError("No chunks created from knowledge base")

            # Step 2: Build the keyword (BM25) index
            search_texts = [self._search_text(chunk) for chunk in self.chunks]
            self.bm25 = BM25Okapi([tokenize(text) for text in search_texts])

            # Step 3: Load cached embeddings or generate new ones
            self.embeddings = self._load_or_build_embeddings(search_texts)

            logger.info(f"Knowledge base ready: {len(self.chunks)} chunks")
            return {'success': True, 'chunks': len(self.chunks), 'cached': False}

    def query_documents(self, query: str, top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Retrieve the most relevant chunks for a query.

        Args:
            query: User question
            top_k: Number of chunks to return

        Returns:
            List of chunk dicts with similarity (cosine), bm25_score and fused score, best first
        """
        if self.embeddings is None:
            self.load_knowledge_base()

        top_k = top_k or RETRIEVAL_SETTINGS["top_k"]
        rrf_k = RETRIEVAL_SETTINGS["rrf_k"]

        similarities = self.embeddings @ embed_texts([query], is_query=True)[0]
        bm25_scores = self.bm25.get_scores(expand_query(tokenize(query)))

        # Reciprocal Rank Fusion of the dense and keyword rankings
        fused_scores = np.zeros(len(self.chunks))
        for rank, index in enumerate(np.argsort(-similarities)):
            fused_scores[index] += 1.0 / (rrf_k + rank + 1)
        for rank, index in enumerate(np.argsort(-bm25_scores)):
            if bm25_scores[index] > 0:  # no keyword overlap = no BM25 vote
                fused_scores[index] += 1.0 / (rrf_k + rank + 1)

        results = []
        for index in np.argsort(-fused_scores)[:top_k]:
            chunk = self.chunks[index]
            results.append({
                'chunk_id': chunk['chunk_id'],
                'section': chunk['section'],
                'content': chunk['text'],
                'filename': chunk['metadata']['filename'],
                'similarity': round(float(similarities[index]), 3),
                'bm25_score': round(float(bm25_scores[index]), 2),
                'score': round(float(fused_scores[index]), 4),
            })

        logger.debug(f"Retrieved {len(results)} chunks for query: {query}")
        return results

    def list_sections(self) -> List[Dict[str, Any]]:
        """List knowledge-base chunks (without text) for the UI."""
        if self.embeddings is None:
            self.load_knowledge_base()
        return [
            {'chunk_id': chunk['chunk_id'], 'section': chunk['section'],
             'filename': chunk['metadata']['filename'], 'words': len(chunk['text'].split())}
            for chunk in self.chunks
        ]

    def _search_text(self, chunk: Dict[str, Any]) -> str:
        """Text used for indexing: heading path + body."""
        return f"{chunk['section']}\n{chunk['text']}"

    def _load_or_build_embeddings(self, search_texts: List[str]) -> np.ndarray:
        """Embeddings are cached per (embedding model, chunk texts) fingerprint."""
        cache_dir = KNOWLEDGE_BASE["cache_dir"]
        cache_dir.mkdir(parents=True, exist_ok=True)

        fingerprint = hashlib.sha256(
            json.dumps([EMBEDDING_CONFIG["model"]] + search_texts).encode()
        ).hexdigest()[:16]
        cache_path = cache_dir / f"embeddings_{fingerprint}.npy"

        if cache_path.exists():
            logger.info(f"Loading cached embeddings: {cache_path.name}")
            return np.load(cache_path)

        logger.info(f"Generating embeddings for {len(search_texts)} chunks...")
        embeddings = embed_texts(search_texts)

        for old_cache in cache_dir.glob("embeddings_*.npy"):
            old_cache.unlink()
        np.save(cache_path, embeddings)
        return embeddings


# Singleton instance
rag_pipeline = RAGPipeline()
