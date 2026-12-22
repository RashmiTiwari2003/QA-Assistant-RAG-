"""
Context-Aware Q&A Assistant API
Run: uvicorn main:app --reload --port 8010
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.runtime.config import API_SETTINGS
from app.services.rag_pipeline import rag_pipeline
from app.logger import get_logger

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Build the index at startup so the first question isn't slow
    try:
        rag_pipeline.load_knowledge_base()
    except Exception as e:
        logger.error(f"Could not load knowledge base at startup (is Ollama running?): {e}")
    yield


app = FastAPI(title="Context-Aware Q&A Assistant", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=API_SETTINGS["cors_allowed_origins"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
