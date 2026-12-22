from fastapi import APIRouter, HTTPException
from app.api.schemas import AskRequest, AskResponse
from app.runtime.config import SYSTEM_DEFAULT_LLM, EMBEDDING_CONFIG
from app.runtime.embeddings import get_ollama_client
from app.runtime.qna import answer_question
from app.services.rag_pipeline import rag_pipeline
from app.logger import get_logger
logger = get_logger("routes")

router = APIRouter(prefix="/api")


@router.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest):
    question = payload.question.strip()
    try:
        return answer_question(question)
    except Exception as e:
        logger.error(f"Failed to answer question: {question}: {e}", exc_info=True)
        raise HTTPException(status_code=503, detail="The assistant is unavailable. Is Ollama running?")


@router.get("/health")
def health():
    try:
        models = [m["model"] for m in get_ollama_client().list()["models"]]
        ollama_ok = True
    except Exception as e:
        logger.warning(f"Ollama health check failed: {e}")
        models, ollama_ok = [], False

    return {
        'success': ollama_ok,
        'ollama': ollama_ok,
        'llm_model': SYSTEM_DEFAULT_LLM["model"],
        'embedding_model': EMBEDDING_CONFIG["model"],
        'llm_available': any(m.startswith(SYSTEM_DEFAULT_LLM["model"]) for m in models),
        'embedding_available': any(m.startswith(EMBEDDING_CONFIG["model"]) for m in models),
        'chunks_loaded': len(rag_pipeline.chunks),
    }


@router.get("/knowledge-base")
def knowledge_base():
    sections = rag_pipeline.list_sections()
    return {'success': True, 'total_chunks': len(sections), 'sections': sections}
