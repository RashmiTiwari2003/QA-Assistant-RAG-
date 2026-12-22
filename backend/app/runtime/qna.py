"""
QnA Runtime Service
Answers questions using ONLY the knowledge base: retrieve -> relevance gate -> grounded LLM -> evidence check
Three layers stop hallucinated answers:
  1. Relevance gate: if no chunk is similar enough, answer "not found" without calling the LLM
  2. Grounded prompt: the LLM must quote evidence from the excerpts, or say it can't answer
  3. Evidence check: every quote must really appear in the excerpt it cites; an answer with
     no verified evidence is replaced by "not found"
"""

from typing import List, Dict, Any, Optional, Tuple
import json
import re
import time
from difflib import SequenceMatcher
from app.runtime.config import SYSTEM_DEFAULT_LLM, RETRIEVAL_SETTINGS
from app.runtime.embeddings import get_ollama_client
from app.services.rag_pipeline import rag_pipeline
from app.logger import get_logger
logger = get_logger("qna")

NOT_FOUND_MESSAGE = (
    "I couldn't find this in the Acme Corp employee handbook, so I can't answer it. "
    "Please check with HR."
)

SYSTEM_PROMPT = (
    "You are the Acme Corp HR assistant. You answer employee questions using ONLY the "
    "handbook excerpts provided in <context>.\n\n"
    "Rules:\n"
    "1. Use only the information in <context>. Do not use outside knowledge, even if you know "
    "the answer (for example US law or general facts).\n"
    "2. First collect evidence: copy the exact sentence(s) from the context that answer the "
    "question, word for word, with the id of the excerpt they come from.\n"
    "3. If the excerpts do not contain the answer, set \"answerable\" to false, leave "
    "\"evidence\" empty, and in \"answer\" briefly say what is not covered. Never guess or fill gaps.\n"
    "4. If the context answers only part of the question, answer that part and clearly say "
    "which part is not covered.\n"
    "5. If the question assumes something the context contradicts, correct it (e.g. \"No, ...\").\n"
    "6. Keep \"answer\" short (1-4 sentences). Keep numbers and units exactly as written in the "
    "context (e.g. write \"one week\", do not convert it to days).\n\n"
    "Return JSON with this shape:\n"
    "{\"evidence\": [{\"id\": \"C1\", \"quote\": \"exact sentence from C1\"}], "
    "\"answerable\": true, \"answer\": \"...\"}\n\n"
    "Example 1\n"
    "<context>\n"
    "<excerpt id=\"C1\" section=\"Benefits > Gym\">Employees receive a $50 monthly gym allowance.</excerpt>\n"
    "</context>\n"
    "Question: How much is the gym allowance?\n"
    "{\"evidence\": [{\"id\": \"C1\", \"quote\": \"Employees receive a $50 monthly gym allowance.\"}], "
    "\"answerable\": true, \"answer\": \"Employees get a $50 monthly gym allowance.\"}\n\n"
    "Example 2\n"
    "<context>\n"
    "<excerpt id=\"C1\" section=\"Benefits > Gym\">Employees receive a $50 monthly gym allowance.</excerpt>\n"
    "</context>\n"
    "Question: Does the company pay for yoga classes?\n"
    "{\"evidence\": [], \"answerable\": false, \"answer\": \"The handbook excerpts don't mention "
    "yoga classes; they only cover a $50 monthly gym allowance.\"}"
)

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "quote": {"type": "string"}},
                "required": ["id", "quote"],
            },
        },
        "answerable": {"type": "boolean"},
        "answer": {"type": "string"},
    },
    "required": ["evidence", "answerable", "answer"],
}

WORD_PATTERN = re.compile(r"[a-z0-9$%]+")


def build_context_from_chunks(chunks: List[Dict[str, Any]]) -> Tuple[str, Dict[str, Dict[str, Any]]]:
    """
    Build the <context> block. Chunks get short ids (C1, C2, ...) that a small model
    can copy reliably; the returned map links them back to the chunks.
    """
    id_map = {}
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        short_id = f"C{i}"
        id_map[short_id] = chunk
        context_parts.append(
            f"<excerpt id=\"{short_id}\" section=\"{chunk['section']}\">\n"
            f"{chunk['content']}\n"
            f"</excerpt>"
        )

    return "<context>\n" + "\n".join(context_parts) + "\n</context>", id_map


def generate_qna_response(question: str, context: str) -> Dict[str, Any]:
    """
    Ask the LLM for a grounded answer in JSON (evidence, answerable, answer).

    Args:
        question: User question
        context: <context> block built from retrieved chunks

    Returns:
        Parsed JSON dict from the model
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{context}\n\nQuestion: {question}"},
    ]

    try:
        response = get_ollama_client().chat(
            model=SYSTEM_DEFAULT_LLM["model"],
            messages=messages,
            format=OUTPUT_SCHEMA,
            think=False,
            options={
                "temperature": SYSTEM_DEFAULT_LLM["temperature"],
                "num_ctx": SYSTEM_DEFAULT_LLM["num_ctx"],
            },
        )
        return json.loads(response["message"]["content"])
    except json.JSONDecodeError as e:
        logger.warning(f"Model returned invalid JSON: {e}")
        return {"evidence": [], "answerable": False, "answer": ""}


def quote_is_supported(quote: str, text: str, min_overlap: float = 0.8) -> bool:
    """
    Check that a quote really appears in the source text. Small differences are allowed
    (punctuation, a dropped or changed word, "relocate" vs "have relocated"):
    >= min_overlap of the quote's words must align, in order, with a compact span of the text.
    """
    quote_words = WORD_PATTERN.findall(quote.lower())
    text_words = WORD_PATTERN.findall(text.lower())
    if len(quote_words) < 3:
        return False
    if " ".join(quote_words) in " ".join(text_words):
        return True

    # Word-level alignment between the quote and the source text
    blocks = [b for b in SequenceMatcher(None, quote_words, text_words, autojunk=False).get_matching_blocks() if b.size]
    if not blocks:
        return False
    matched = sum(b.size for b in blocks)

    # The matched words must sit close together in the source, not be scattered across it
    span = (blocks[-1].b + blocks[-1].size) - blocks[0].b
    is_compact = span <= int(len(quote_words) * 1.5) + 3

    return is_compact and matched / len(quote_words) >= min_overlap


def verify_evidence(evidence: List[Dict[str, Any]], id_map: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep only evidence whose quote is found in the excerpt it cites; one source per chunk."""
    sources = {}
    for item in evidence or []:
        chunk = id_map.get(str(item.get("id", "")).strip())
        quote = (item.get("quote") or "").strip()
        if not chunk or chunk['chunk_id'] in sources:
            continue
        if quote_is_supported(quote, chunk['content']):
            sources[chunk['chunk_id']] = {**chunk, 'quote': quote}
        else:
            logger.debug(f"Rejected unsupported quote for {chunk['chunk_id']}: {quote}")

    return list(sources.values())


def answer_question(
    question: str,
    top_k: Optional[int] = None,
    similarity_threshold: Optional[float] = None,
    use_gate: bool = True,
) -> Dict[str, Any]:
    """
    Answer a question from the knowledge base.

    Args:
        question: User question
        top_k: Number of chunks to retrieve
        similarity_threshold: Relevance gate threshold (cosine similarity)
        use_gate: Disable to always call the LLM (used in evaluation ablations)

    Returns:
        Dict with answer, answerable, status (answered | gated | model_refused | unverified),
        cited sources, retrieved chunks and latency
    """
    start_time = time.perf_counter()
    threshold = similarity_threshold if similarity_threshold is not None else RETRIEVAL_SETTINGS["similarity_threshold"]

    # Step 1: Retrieve relevant chunks
    chunks = rag_pipeline.query_documents(question, top_k=top_k)
    top_similarity = max((chunk['similarity'] for chunk in chunks), default=0.0)

    result = {
        'success': True,
        'question': question,
        'answer': NOT_FOUND_MESSAGE,
        'answerable': False,
        'status': '',
        'sources': [],
        'retrieved': chunks,
        'top_similarity': top_similarity,
        'model_answer': None,
    }

    def finish(**updates) -> Dict[str, Any]:
        result.update(updates)
        result['latency_ms'] = int((time.perf_counter() - start_time) * 1000)
        logger.info(f"[{result['status']}] sim={top_similarity} {result['latency_ms']}ms | {question}")
        return result

    # Step 2: Relevance gate
    if use_gate and top_similarity < threshold:
        return finish(status='gated')

    # Step 3: Grounded generation
    context, id_map = build_context_from_chunks(chunks)
    response = generate_qna_response(question, context)
    model_answer = (response.get("answer") or "").strip()

    if not response.get("answerable"):
        return finish(status='model_refused', answer=model_answer or NOT_FOUND_MESSAGE,
                      model_answer=model_answer)

    # Step 4: Verify evidence quotes against the cited excerpts
    sources = verify_evidence(response.get("evidence"), id_map)
    if not sources:
        return finish(status='unverified', model_answer=model_answer)

    return finish(status='answered', answer=model_answer, answerable=True,
                  sources=sources, model_answer=model_answer)
