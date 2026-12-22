"""
Text Chunking Service for RAG
Splits markdown knowledge-base files into heading-based chunks for embedding and retrieval
"""

from typing import List, Dict, Any, Tuple
from pathlib import Path
import re
from app.runtime.config import CHUNKING_SETTINGS
from app.logger import get_logger
logger = get_logger("text_chunker")

HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.*)$")


class TextChunker:
    """
    Split markdown into one chunk per section (the text under a heading).
    Each chunk keeps its heading path, e.g. "Time > Paid time off (PTO)", which is
    used for citations and prepended to the text for retrieval.
    """

    def __init__(self, max_chunk_words: int = 300, min_chunk_words: int = 12):
        """
        Initialize chunker.

        Args:
            max_chunk_words: Sections longer than this are split on paragraph boundaries
            min_chunk_words: Chunks shorter than this (e.g. one-line section intros) are dropped
        """
        self.max_chunk_words = max_chunk_words
        self.min_chunk_words = min_chunk_words

    def chunk_markdown(self, text: str, filename: str) -> List[Dict[str, Any]]:
        """
        Split a markdown document into section chunks.

        Args:
            text: Markdown text
            filename: Source filename (used in chunk ids and metadata)

        Returns:
            List of chunk dictionaries with chunk_id, section, text and metadata
        """
        sections = self._split_sections(text)
        stem = Path(filename).stem

        chunks = []
        for section, body in sections:
            for part in self._split_long_section(body):
                if len(part.split()) < self.min_chunk_words:
                    continue
                chunks.append({
                    'chunk_id': f"{stem}#{len(chunks) + 1}",
                    'chunk_index': len(chunks),
                    'section': section,
                    'text': part,
                    'metadata': {'filename': filename},
                })

        logger.info(f"Created {len(chunks)} chunks from {filename}")
        return chunks

    def chunk_files(self, files: List[Path]) -> List[Dict[str, Any]]:
        """Chunk every knowledge-base file."""
        all_chunks = []
        for path in files:
            all_chunks.extend(self.chunk_markdown(path.read_text(encoding="utf-8"), path.name))
        return all_chunks

    def _split_sections(self, text: str) -> List[Tuple[str, str]]:
        """Return (heading path, body) for every section that has body text."""
        heading_stack = []  # (level, title)
        sections = []
        body_lines = []

        def flush():
            body = "\n".join(body_lines).strip()
            # Skip the document title (level 1) in the heading path
            path_titles = [title for level, title in heading_stack if level > 1]
            if body:
                sections.append((" > ".join(path_titles) or "Introduction", body))
            body_lines.clear()

        for line in text.splitlines():
            match = HEADING_PATTERN.match(line)
            if match:
                flush()
                level, title = len(match.group(1)), match.group(2).strip()
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                heading_stack.append((level, title))
            else:
                body_lines.append(line)
        flush()

        return sections

    def _split_long_section(self, body: str) -> List[str]:
        """Split a long section into parts of at most ~max_chunk_words, on paragraph boundaries."""
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]

        parts, current, word_count = [], [], 0
        for paragraph in paragraphs:
            words = len(paragraph.split())
            if current and word_count + words > self.max_chunk_words:
                parts.append("\n\n".join(current))
                current, word_count = [], 0
            current.append(paragraph)
            word_count += words

        if current:
            parts.append("\n\n".join(current))
        return parts


# Singleton instance with default settings
text_chunker = TextChunker(
    max_chunk_words=CHUNKING_SETTINGS["max_chunk_words"],
    min_chunk_words=CHUNKING_SETTINGS["min_chunk_words"],
)
