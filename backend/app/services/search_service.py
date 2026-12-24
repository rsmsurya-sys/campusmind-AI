"""
Hybrid Search (BM25 + Vector Search) and Reranking Service.

Pipeline stage:
    Query Understanding -> Hybrid Search (RRF) -> Reranking -> Top-K Context
"""

import logging
import re
from typing import Dict, List, Optional, Tuple

from rank_bm25 import BM25Okapi

from app.config import get_settings
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)

# Minimal English stopwords for clean BM25 tokenization
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "as", "and",
    "or", "but", "if", "what", "when", "where", "who", "how", "why", "can",
    "could", "should", "would", "do", "does", "did", "me", "my", "i", "we",
    "our", "you", "your", "please", "tell", "about", "give", "get", "much",
}


def tokenize(text: str) -> List[str]:
    """Tokenize English and Tamil words for BM25 keyword matching."""
    raw_tokens = re.findall(r"[\w\u0B80-\u0BFF]+", text.lower())
    filtered = [t for t in raw_tokens if len(t) > 1 and t not in STOPWORDS]
    return filtered or raw_tokens


class HybridSearchService:
    """Combines BM25 lexical search with ChromaDB vector search and reranking."""

    def __init__(self) -> None:
        self._cross_encoder = None
        self._bm25_cache: Dict[str, Tuple[int, BM25Okapi, List[Dict]]] = {}

    def _get_bm25_index(self, category: Optional[str]) -> Tuple[Optional[BM25Okapi], List[Dict]]:
        """Build or reuse a lightweight BM25 index synced to ChromaDB chunk count."""
        cache_key = category or "__ALL__"
        chunks = embedding_service.get_all_chunks(category=category)
        if not chunks:
            return None, []

        cached = self._bm25_cache.get(cache_key)
        if cached and cached[0] == len(chunks):
            # Also verify IDs match in case a document was replaced
            if [c["chunk_id"] for c in cached[2]] == [c["chunk_id"] for c in chunks]:
                return cached[1], cached[2]

        corpus_tokens = [tokenize(c["text"]) for c in chunks]
        bm25 = BM25Okapi(corpus_tokens)
        self._bm25_cache[cache_key] = (len(chunks), bm25, chunks)
        return bm25, chunks

    def invalidate_cache(self) -> None:
        """Clear BM25 cache after document upload or deletion."""
        self._bm25_cache.clear()

    def _bm25_search(self, query: str, top_k: int, category: Optional[str]) -> List[Dict]:
        bm25, chunks = self._get_bm25_index(category=category)
        if not bm25 or not chunks:
            return []

        q_tokens = tokenize(query)
        if not q_tokens:
            return []

        scores = bm25.get_scores(q_tokens)
        max_score = float(max(scores)) if len(scores) > 0 else 0.0
        if max_score <= 0:
            return []

        ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        hits: List[Dict] = []
        for idx in ranked_indices:
            raw_score = float(scores[idx])
            if raw_score <= 0:
                continue
            chunk = chunks[idx]
            hits.append(
                {
                    "chunk_id": chunk["chunk_id"],
                    "text": chunk["text"],
                    "metadata": chunk["metadata"],
                    "bm25_score": raw_score / max_score,  # normalized [0, 1]
                    "bm25_raw": raw_score,
                }
            )
        return hits

    def _reciprocal_rank_fusion(
        self,
        vector_hits: List[Dict],
        bm25_hits: List[Dict],
        k: int = 60,
    ) -> List[Dict]:
        """Merge vector and BM25 rankings using Reciprocal Rank Fusion (RRF)."""
        merged: Dict[str, Dict] = {}

        for rank, hit in enumerate(vector_hits, start=1):
            cid = hit["chunk_id"]
            entry = merged.setdefault(
                cid,
                {
                    "chunk_id": cid,
                    "text": hit["text"],
                    "metadata": hit["metadata"],
                    "vector_score": 0.0,
                    "bm25_score": 0.0,
                    "rrf_score": 0.0,
                },
            )
            entry["vector_score"] = max(entry["vector_score"], hit.get("vector_score", 0.0))
            entry["rrf_score"] += 1.0 / (k + rank)

        for rank, hit in enumerate(bm25_hits, start=1):
            cid = hit["chunk_id"]
            entry = merged.setdefault(
                cid,
                {
                    "chunk_id": cid,
                    "text": hit["text"],
                    "metadata": hit["metadata"],
                    "vector_score": 0.0,
                    "bm25_score": 0.0,
                    "rrf_score": 0.0,
                },
            )
            entry["bm25_score"] = max(entry["bm25_score"], hit.get("bm25_score", 0.0))
            entry["rrf_score"] += 1.0 / (k + rank)

        return sorted(merged.values(), key=lambda x: x["rrf_score"], reverse=True)

    def _get_cross_encoder(self):
        settings = get_settings()
        if not settings.use_cross_encoder:
            return None
        if self._cross_encoder is None:
            try:
                from sentence_transformers import CrossEncoder

                logger.info("Loading CrossEncoder: %s", settings.cross_encoder_model)
                self._cross_encoder = CrossEncoder(settings.cross_encoder_model)
            except Exception as exc:
                logger.warning("CrossEncoder unavailable, using multi-signal reranker: %s", exc)
                return None
        return self._cross_encoder

    def _rerank(
        self,
        query: str,
        candidates: List[Dict],
        routed_category: str,
        top_k: int,
    ) -> List[Dict]:
        """
        Rerank hybrid candidates using:
        - Optional Cross-Encoder (when USE_CROSS_ENCODER=true)
        - Otherwise: Multi-signal reranker combining cosine similarity,
          normalized BM25, query term coverage, and routed category affinity.
        """
        if not candidates:
            return []

        cross_encoder = self._get_cross_encoder()
        if cross_encoder is not None:
            pairs = [(query, c["text"]) for c in candidates]
            ce_scores = cross_encoder.predict(pairs)
            for c, s in zip(candidates, ce_scores):
                # Map logit-like score to (0, 1) with simple clamping/sigmoid blend
                ce_norm = 1.0 / (1.0 + pow(2.718281828, -float(s)))
                c["final_score"] = round(0.65 * ce_norm + 0.35 * c["vector_score"], 4)
            candidates.sort(key=lambda x: x["final_score"], reverse=True)
            return candidates[:top_k]

        q_tokens = set(tokenize(query))
        for c in candidates:
            doc_tokens = set(tokenize(c["text"]))
            coverage = (len(q_tokens & doc_tokens) / len(q_tokens)) if q_tokens else 0.0
            cat_match = 1.0 if (c["metadata"].get("category") == routed_category) else 0.0

            # Weighted blend emphasizing semantic similarity while rewarding exact terms
            score = (
                0.50 * c["vector_score"]
                + 0.25 * c["bm25_score"]
                + 0.15 * coverage
                + 0.10 * cat_match
            )
            c["term_coverage"] = round(coverage, 3)
            c["final_score"] = round(min(1.0, max(0.0, score)), 4)

        candidates.sort(key=lambda x: x["final_score"], reverse=True)
        return candidates[:top_k]

    def hybrid_search_and_rerank(
        self,
        search_query: str,
        routed_category: str,
        category_confidence: float,
    ) -> Tuple[List[Dict], Dict]:
        """
        Execute category-routed hybrid search with automatic global fallback.
        """
        settings = get_settings()
        use_category_filter = category_confidence >= 0.50
        used_fallback = False

        if use_category_filter:
            vec_hits = embedding_service.query_vectors(
                search_query, top_k=settings.top_k_vector, category=routed_category
            )
            bm25_hits = self._bm25_search(
                search_query, top_k=settings.top_k_bm25, category=routed_category
            )
            fused = self._reciprocal_rank_fusion(vec_hits, bm25_hits)
            reranked = self._rerank(search_query, fused, routed_category, settings.top_k_final)

            # Fallback to global search if routed category has no strong match
            top_vec = max((c["vector_score"] for c in reranked), default=0.0)
            top_final = reranked[0]["final_score"] if reranked else 0.0
            if not reranked or (top_final < settings.min_relevance_score + 0.08 and top_vec < 0.45):
                used_fallback = True
                all_vec = embedding_service.query_vectors(
                    search_query, top_k=settings.top_k_vector, category=None
                )
                all_bm25 = self._bm25_search(
                    search_query, top_k=settings.top_k_bm25, category=None
                )
                vec_hits = all_vec
                bm25_hits = all_bm25
                fused = self._reciprocal_rank_fusion(all_vec, all_bm25)
                reranked = self._rerank(search_query, fused, routed_category, settings.top_k_final)
        else:
            vec_hits = embedding_service.query_vectors(
                search_query, top_k=settings.top_k_vector, category=None
            )
            bm25_hits = self._bm25_search(
                search_query, top_k=settings.top_k_bm25, category=None
            )
            fused = self._reciprocal_rank_fusion(vec_hits, bm25_hits)
            reranked = self._rerank(search_query, fused, routed_category, settings.top_k_final)

        stats = {
            "used_fallback_search": used_fallback,
            "vector_candidates": len(vec_hits),
            "bm25_candidates": len(bm25_hits),
            "reranked_count": len(reranked),
            "top_score": reranked[0]["final_score"] if reranked else 0.0,
        }
        return reranked, stats


search_service = HybridSearchService()
