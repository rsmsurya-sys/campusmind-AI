"""
End-to-End Agentic RAG Pipeline Orchestrator.

Pipeline:
    User Query
      -> Query Understanding (language detection + bilingual hints + routing)
      -> Hybrid Search (BM25 + ChromaDB Vector Search + RRF)
      -> Reranking (multi-signal or optional Cross-Encoder)
      -> Relevance Gate (prevents hallucination; suggests Support Ticket if missing)
      -> Context Retrieval -> LLM / Grounded Extractive Synthesis
      -> Answer with Document Sources
"""

from app.config import get_settings
from app.database.db import log_chat_event
from app.models import ChatResponse, PipelineTrace, SourceReference
from app.services.embedding_service import embedding_service
from app.services.llm_service import generate_answer
from app.services.routing_service import understand_query
from app.services.search_service import search_service


DISCLAIMER_EN = (
    "CampusMind AI answers strictly from uploaded college documents. "
    "Official requests (condonation, fee extensions, outpasses, scholarships) "
    "are never automatically approved and require college authority verification."
)
DISCLAIMER_TA = (
    "CampusMind AI பதிவேற்றப்பட்ட கல்லூரி ஆவணங்களின் அடிப்படையில் மட்டுமே பதிலளிக்கிறது. "
    "எந்தவொரு கோரிக்கையும் தானாக அங்கீகரிக்கப்படாது; கல்லூரி நிர்வாகத்தின் ஒப்புதல் அவசியம்."
)


def _not_found_message(language: str, category: str) -> str:
    if language == "ta":
        return (
            f"மன்னிக்கவும், '{category}' பிரிவிற்கான பதிவேற்றப்பட்ட கல்லூரி ஆவணங்களில் "
            "உங்கள் கேள்விக்கான துல்லியமான தகவல் கிடைக்கவில்லை. "
            "தவறான தகவலைத் தடுப்பதற்காக நான் யூகித்து பதில் சொல்லவில்லை. "
            "தயவுசெய்து கீழே உள்ள பொத்தானை அழுத்தி Support Ticket உருவாக்கவும்."
        )
    return (
        f"Sorry, I could not find reliable information for your question in the uploaded "
        f"college documents (routed category: {category}). To avoid giving inaccurate details, "
        "I do not guess. Please create a Support Ticket so the college helpdesk staff can respond."
    )


def answer_question(query: str, language_pref: str = "auto") -> ChatResponse:
    settings = get_settings()

    # 1. Query Understanding & Smart Routing
    qu = understand_query(query, language_pref=language_pref)
    disclaimer = DISCLAIMER_TA if qu.response_language == "ta" else DISCLAIMER_EN

    # Handle empty knowledge base honestly
    if embedding_service.count_chunks() == 0:
        msg = (
            "தற்போது எந்தக் கல்லூரி ஆவணமும் பதிவேற்றப்படவில்லை. நிர்வாகி PDF ஆவணங்களைப் பதிவேற்றிய பின் மீண்டும் முயற்சிக்கவும்."
            if qu.response_language == "ta"
            else "No college documents have been uploaded yet. Please ask an admin to upload PDF documents in the Admin panel, or create a Support Ticket."
        )
        trace = PipelineTrace(
            detected_language=qu.detected_language,
            response_language=qu.response_language,
            routed_category=qu.category,
            category_confidence=qu.confidence,
            used_fallback_search=False,
            vector_candidates=0,
            bm25_candidates=0,
            reranked_count=0,
            llm_provider="none",
            top_score=0.0,
        )
        log_chat_event(qu.category, qu.response_language, False, 0.0, "none")
        return ChatResponse(
            answer=msg,
            found=False,
            suggest_ticket=True,
            category=qu.category,
            language=qu.response_language,
            sources=[],
            trace=trace,
            disclaimer=disclaimer,
        )

    # 2. Hybrid Search (BM25 + Vector) & 3. Reranking
    reranked_chunks, stats = search_service.hybrid_search_and_rerank(
        search_query=qu.search_query,
        routed_category=qu.category,
        category_confidence=qu.confidence,
    )

    top_score = stats["top_score"]
    top_vector = max((c.get("vector_score", 0.0) for c in reranked_chunks), default=0.0)
    top_bm25 = max((c.get("bm25_score", 0.0) for c in reranked_chunks), default=0.0)

    # 4. Relevance Gate — do not invent answers if nothing matches closely
    has_relevant_context = bool(reranked_chunks) and (
        top_score >= settings.min_relevance_score
        and (top_vector >= 0.30 or top_bm25 >= 0.50)
    )

    if not has_relevant_context:
        trace = PipelineTrace(
            detected_language=qu.detected_language,
            response_language=qu.response_language,
            routed_category=qu.category,
            category_confidence=qu.confidence,
            used_fallback_search=stats["used_fallback_search"],
            vector_candidates=stats["vector_candidates"],
            bm25_candidates=stats["bm25_candidates"],
            reranked_count=stats["reranked_count"],
            llm_provider="none",
            top_score=top_score,
        )
        log_chat_event(qu.category, qu.response_language, False, top_score, "none")
        return ChatResponse(
            answer=_not_found_message(qu.response_language, qu.category),
            found=False,
            suggest_ticket=True,
            category=qu.category,
            language=qu.response_language,
            sources=[],
            trace=trace,
            disclaimer=disclaimer,
        )

    # 5. Context Retrieval -> LLM / Grounded Synthesis
    answer_text, provider_used = generate_answer(
        original_query=qu.original_query,
        search_query=qu.search_query,
        chunks=reranked_chunks,
        language=qu.response_language,
    )

    # 6. Build Source References (deduplicated by document + page)
    sources: list[SourceReference] = []
    seen_sources = set()
    for chunk in reranked_chunks:
        meta = chunk.get("metadata", {})
        doc_name = meta.get("document_name", "Unknown PDF")
        page_num = int(meta.get("page_number", 1))
        key = (doc_name, page_num)
        if key in seen_sources:
            continue
        seen_sources.add(key)
        excerpt = chunk["text"].replace("\n", " ").strip()
        if len(excerpt) > 220:
            excerpt = excerpt[:217].rstrip() + "..."
        sources.append(
            SourceReference(
                document_name=doc_name,
                category=meta.get("category", "General enquiry"),
                page_number=page_num,
                relevance_score=round(float(chunk.get("final_score", 0.0)), 3),
                excerpt=excerpt,
            )
        )

    trace = PipelineTrace(
        detected_language=qu.detected_language,
        response_language=qu.response_language,
        routed_category=qu.category,
        category_confidence=qu.confidence,
        used_fallback_search=stats["used_fallback_search"],
        vector_candidates=stats["vector_candidates"],
        bm25_candidates=stats["bm25_candidates"],
        reranked_count=stats["reranked_count"],
        llm_provider=provider_used,
        top_score=top_score,
    )
    log_chat_event(qu.category, qu.response_language, True, top_score, provider_used)

    return ChatResponse(
        answer=answer_text,
        found=True,
        suggest_ticket=False,
        category=qu.category,
        language=qu.response_language,
        sources=sources,
        trace=trace,
        disclaimer=disclaimer,
    )
