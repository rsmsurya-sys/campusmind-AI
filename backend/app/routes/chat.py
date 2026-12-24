"""POST /chat endpoint — runs the intelligent Agentic RAG pipeline."""

import logging

from fastapi import APIRouter, HTTPException, status

from app.models import ChatRequest, ChatResponse
from app.services.rag_service import answer_question

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Chat"])


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    """Answer a student question in English or Tamil using grounded RAG retrieval."""
    query = payload.query.strip()
    if len(query) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid question (at least 2 characters).",
        )
    try:
        return answer_question(query=query, language_pref=payload.language)
    except Exception as exc:
        logger.exception("Error processing chat query: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while processing your question.",
        ) from exc
