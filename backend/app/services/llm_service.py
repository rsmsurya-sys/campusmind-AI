"""
Configurable LLM Generation Service.

Supports:
- openai     (OPENAI_API_KEY + LLM_MODEL, e.g. gpt-4o-mini)
- gemini     (GEMINI_API_KEY + LLM_MODEL, e.g. gemini-2.0-flash)
- ollama     (OLLAMA_BASE_URL + LLM_MODEL, e.g. llama3.2)
- extractive (Zero-API-key fallback: strictly grounded extractive synthesis
              directly from retrieved document chunks — NO hallucination,
              NO fake AI answers.)
"""

import logging
import re
from typing import Dict, List

import httpx

from app.config import get_settings
from app.services.search_service import tokenize

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are CampusMind AI, the official College Helpdesk Assistant for Mahendra College of Engineering (MCE).
Follow these strict rules:
1. Answer ONLY using the provided college document context below.
2. NEVER invent, guess, or fabricate dates, fees, rules, phone numbers, or policies.
3. If the context does not contain the answer, clearly state that the information was not found in the uploaded college documents and suggest raising a Support Ticket.
4. Never promise automatic approval for requests (such as condonation, fee extension, outpass, or scholarships); remind the student that official authority approval is required.
5. Keep the answer concise, structured, and student-friendly. Mention the source document name when helpful.
6. Respond strictly in {language_name}. Preserve exact numbers, dates, amounts, and document names accurately."""


def _build_context_block(chunks: List[Dict]) -> str:
    blocks = []
    for idx, chunk in enumerate(chunks, start=1):
        meta = chunk.get("metadata", {})
        doc = meta.get("document_name", "Unknown Document")
        page = meta.get("page_number", 1)
        cat = meta.get("category", "General enquiry")
        blocks.append(f"[Source {idx}: {doc} | Category: {cat} | Page {page}]\n{chunk['text']}")
    return "\n\n".join(blocks)


def _call_openai(query: str, context: str, language: str) -> str:
    settings = get_settings()
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is not configured.")
    lang_name = "Tamil (தமிழ்)" if language == "ta" else "English"
    payload = {
        "model": settings.llm_model,
        "temperature": settings.llm_temperature,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.format(language_name=lang_name)},
            {"role": "user", "content": f"Context:\n{context}\n\nStudent Question: {query}"},
        ],
    }
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()


def _call_gemini(query: str, context: str, language: str) -> str:
    settings = get_settings()
    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is not configured.")
    lang_name = "Tamil (தமிழ்)" if language == "ta" else "English"
    model_name = settings.llm_model if "gemini" in settings.llm_model.lower() else "gemini-2.0-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
    prompt = (
        f"{SYSTEM_PROMPT.format(language_name=lang_name)}\n\n"
        f"Context:\n{context}\n\nStudent Question: {query}"
    )
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            url,
            params={"key": settings.gemini_api_key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": settings.llm_temperature},
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def _call_ollama(query: str, context: str, language: str) -> str:
    settings = get_settings()
    lang_name = "Tamil (தமிழ்)" if language == "ta" else "English"
    payload = {
        "model": settings.llm_model,
        "stream": False,
        "options": {"temperature": settings.llm_temperature},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.format(language_name=lang_name)},
            {"role": "user", "content": f"Context:\n{context}\n\nStudent Question: {query}"},
        ],
    }
    with httpx.Client(timeout=45.0) as client:
        resp = client.post(f"{settings.ollama_base_url.rstrip('/')}/api/chat", json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data["message"]["content"].strip()


def _extract_complete_bullets(raw_chunk_text: str) -> List[str]:
    """
    Reconstruct wrapped PDF lines into complete, clean sentences/bullets.
    Prevents mid-sentence truncation and strips metadata/disclaimer headers.
    """
    # Join hyphenated line wraps and normalize spaces line-by-line
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1-\2", raw_chunk_text)
    raw_lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()]

    merged: List[str] = []
    for ln in raw_lines:
        if not ln:
            continue
        # Start a new item on bullet glyph or numbered heading
        if ln.startswith(("•", "●", "▪")) or re.match(r"^\d+\.\s+[A-Z]", ln):
            merged.append(ln.lstrip("•●▪ ").strip())
        elif merged and not merged[-1].endswith((".", ":", "?", "!")) and len(merged[-1]) < 260:
            # Join wrapped continuation line onto previous bullet
            merged[-1] = f"{merged[-1]} {ln}"
        else:
            merged.append(ln)

    cleaned_items: List[str] = []
    for item in merged:
        # Split combined paragraph into individual complete sentences if very long
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", item) if len(item) > 220 else [item]
        for part in parts:
            clean = re.sub(r"\s+", " ", part).strip(" •-:")
            if len(clean) < 28:
                continue
            lower = clean.lower()
            if (
                "fictional sample document" in lower
                or "sample demonstration document" in lower
                or "mahendra college of engineering (mce)" == lower
                or lower.startswith("category:")
                or "circular no:" in lower
                or lower.startswith("disclaimer:")
                or lower.startswith("quick reference summary")
            ):
                continue
            # Skip bare numbered section titles like "2. Hostel Facilities and Timings"
            if re.match(r"^\d+\.\s+[A-Za-z &(),-]+$", clean) and len(clean.split()) <= 9:
                continue
            # Skip short title-case headers without numbers/punctuation
            if not any(ch in clean for ch in (":", "%", "Rs", "AM", "PM", ".", ",")) and len(clean.split()) <= 8:
                continue
            cleaned_items.append(clean)
    return cleaned_items


def _extractive_answer(search_query: str, chunks: List[Dict], language: str) -> str:
    """
    Strictly grounded extractive response built ONLY from the retrieved PDF text.
    Ranks complete sentences/bullets across the top chunks by query token overlap so
    students receive exact college facts without hallucination or API dependency.
    """
    q_tokens = set(tokenize(search_query))
    scored_lines: List[tuple[float, str, str, int]] = []
    seen = set()

    for chunk_rank, chunk in enumerate(chunks):
        meta = chunk.get("metadata", {})
        doc = meta.get("document_name", "college document")
        page = int(meta.get("page_number", 1))
        chunk_score = float(chunk.get("final_score", 0.0))

        for clean in _extract_complete_bullets(chunk["text"]):
            norm_key = clean.lower()[:80]
            if norm_key in seen:
                continue
            seen.add(norm_key)

            l_tokens = set(tokenize(clean))
            overlap = len(q_tokens & l_tokens) / max(len(q_tokens), 1)
            fact_bonus = 0.08 if re.search(r"\d", clean) else 0.0
            score = 0.52 * overlap + 0.32 * chunk_score + 0.08 * (1.0 / (chunk_rank + 1)) + fact_bonus
            scored_lines.append((score, clean, doc, page))

    scored_lines.sort(key=lambda x: x[0], reverse=True)
    selected = scored_lines[:5]

    if not selected:
        if language == "ta":
            return (
                "பதிவேற்றப்பட்ட கல்லூரி ஆவணங்களில் இருந்து இந்தக் கேள்விக்கான துல்லியமான "
                "பதிலை எடுக்க முடியவில்லை. தயவுசெய்து Support Ticket உருவாக்கவும்."
            )
        return (
            "I could not extract a clear answer from the uploaded college documents. "
            "Please raise a Support Ticket so the college team can assist you."
        )

    bullets = "\n".join(f"- {line} ({doc}, p.{page})" for _, line, doc, page in selected)

    if language == "ta":
        return (
            "பதிவேற்றப்பட்ட கல்லூரி ஆவணங்களின் அடிப்படையில் கிடைத்த அதிகாரப்பூர்வ தகவல்கள்:\n\n"
            f"{bullets}\n\n"
            "குறிப்பு: மேலே உள்ள ஆவணப் பகுதிகள் மூல PDF கோப்பில் ஆங்கிலத்தில் உள்ளன. "
            "முழு தமிழ் சுருக்கத்திற்கு backend .env கோப்பில் LLM_PROVIDER (openai/gemini/ollama) "
            "அமைக்கலாம்."
        )

    return (
        "Based on the uploaded college documents, here is the relevant information:\n\n"
        f"{bullets}\n\n"
        "Note: Generated in strict extractive mode directly from retrieved document sources."
    )


def generate_answer(
    original_query: str,
    search_query: str,
    chunks: List[Dict],
    language: str,
) -> tuple[str, str]:
    """
    Generate a grounded answer from retrieved chunks using the configured provider.

    Returns:
        (answer_text, provider_used)
    """
    settings = get_settings()
    provider = settings.llm_provider.strip().lower()
    context = _build_context_block(chunks)

    if provider == "openai":
        try:
            return _call_openai(original_query, context, language), f"openai:{settings.llm_model}"
        except Exception as exc:
            logger.warning("OpenAI call failed, falling back to extractive mode: %s", exc)
            return _extractive_answer(search_query, chunks, language), "extractive (openai fallback)"

    if provider == "gemini":
        try:
            return _call_gemini(original_query, context, language), f"gemini:{settings.llm_model}"
        except Exception as exc:
            logger.warning("Gemini call failed, falling back to extractive mode: %s", exc)
            return _extractive_answer(search_query, chunks, language), "extractive (gemini fallback)"

    if provider == "ollama":
        try:
            return _call_ollama(original_query, context, language), f"ollama:{settings.llm_model}"
        except Exception as exc:
            logger.warning("Ollama call failed, falling back to extractive mode: %s", exc)
            return _extractive_answer(search_query, chunks, language), "extractive (ollama fallback)"

    return _extractive_answer(search_query, chunks, language), "extractive"
