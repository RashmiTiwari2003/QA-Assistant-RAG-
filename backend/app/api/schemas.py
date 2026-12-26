from typing import List, Optional
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)


class SourceSchema(BaseModel):
    chunk_id: str
    section: str
    content: str
    filename: str
    similarity: float
    quote: Optional[str] = None


class AskResponse(BaseModel):
    success: bool
    question: str
    answer: str
    not_covered: Optional[str] = None
    answerable: bool
    status: str
    sources: List[SourceSchema]
    retrieved: List[SourceSchema]
    top_similarity: float
    latency_ms: int
