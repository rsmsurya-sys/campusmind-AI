"""
PDF Ingestion, Chunking, Embedding, and Vector Store Service.

Supports TWO vector store backends toggled via VECTOR_STORE_BACKEND in .env:
- chroma      (default): Persistent ChromaDB (best for AWS EC2 / full local setup)
- json_numpy:            Ultra-lightweight pure-NumPy cosine store persisted to JSON
                         (<15 MB RAM — built for Render Free Tier 512 MB & zero grpcio)

Supports multiple embedding providers toggled via EMBEDDING_PROVIDER in .env:
- local:  Sentence Transformers (`paraphrase-multilingual-MiniLM-L12-v2`)
- gemini: Google Gemini embedding API (`text-embedding-004` via httpx, <5 MB RAM)
- openai: OpenAI embedding API (`text-embedding-3-small` via httpx, <5 MB RAM)
- tfidf:  Zero-API-key hashed char/word n-gram NumPy embeddings (<5 MB RAM)
- auto:   Picks gemini -> openai -> local (if installed) -> tfidf
"""

import hashlib
import json
import logging
import math
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import httpx
import numpy as np
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.config import get_settings

logger = logging.getLogger(__name__)

HASH_DIM = 512


def _hashed_embed(text: str, dim: int = HASH_DIM) -> List[float]:
    """
    Lightweight deterministic feature-hashed word + char n-gram embedding.
    Requires zero ML frameworks, zero API keys, and <5 MB RAM.
    """
    vec = np.zeros(dim, dtype=np.float32)
    clean = re.sub(r"\s+", " ", (text or "").lower()).strip()
    if not clean:
        return vec.tolist()

    words = re.findall(r"[\w\u0B80-\u0BFF]+", clean)
    features: List[Tuple[str, float]] = []

    for w in words:
        if len(w) <= 1:
            continue
        features.append((f"w:{w}", 1.8))
        # Character 3-grams capture plurals, prefixes, and partial matches
        padded = f"<{w}>"
        for i in range(max(0, len(padded) - 2)):
            features.append((f"c:{padded[i:i+3]}", 0.5))

    # Word bigrams boost exact phrase matches ("hall ticket", "hostel fee")
    for i in range(len(words) - 1):
        features.append((f"b:{words[i]}_{words[i+1]}", 2.2))

    if not features:
        return vec.tolist()

    counts: Dict[str, float] = {}
    for feat, weight in features:
        counts[feat] = counts.get(feat, 0.0) + weight

    for feat, val in counts.items():
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign * (1.0 + math.log(val))

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return vec.tolist()


def _resolve_embedding_provider() -> str:
    settings = get_settings()
    prov = settings.embedding_provider.strip().lower()
    if prov != "auto":
        return prov
    if settings.gemini_api_key:
        return "gemini"
    if settings.openai_api_key:
        return "openai"
    try:
        import sentence_transformers  # noqa: F401
        return "local"
    except ImportError:
        return "tfidf"


def _embed_gemini(texts: List[str], api_key: str) -> List[List[float]]:
    url = "https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:batchEmbedContents"
    requests_body = [
        {"model": "models/text-embedding-004", "content": {"parts": [{"text": t}]}}
        for t in texts
    ]
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(url, params={"key": api_key}, json={"requests": requests_body})
        resp.raise_for_status()
        data = resp.json()
    vectors = []
    for emb in data.get("embeddings", []):
        arr = np.array(emb["values"], dtype=np.float32)
        norm = float(np.linalg.norm(arr))
        if norm > 0:
            arr /= norm
        vectors.append(arr.tolist())
    return vectors


def _embed_openai(texts: List[str], api_key: str) -> List[List[float]]:
    url = "https://api.openai.com/v1/embeddings"
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            url,
            headers={"Authorization": f"Bearer {api_key}"},
            json={"model": "text-embedding-3-small", "input": texts},
        )
        resp.raise_for_status()
        data = resp.json()
    ordered = sorted(data.get("data", []), key=lambda x: x["index"])
    vectors = []
    for item in ordered:
        arr = np.array(item["embedding"], dtype=np.float32)
        norm = float(np.linalg.norm(arr))
        if norm > 0:
            arr /= norm
        vectors.append(arr.tolist())
    return vectors


class EmbeddingService:
    """Manages embeddings and vector storage (ChromaDB or lightweight JSON+NumPy)."""

    def __init__(self) -> None:
        self._model = None
        self._client = None
        self._collection = None
        self._json_cache: Optional[List[Dict]] = None
        self._json_loaded_path: Optional[Path] = None
        self._last_provider: Optional[str] = None

    @property
    def backend_mode(self) -> str:
        return get_settings().vector_store_backend.strip().lower()

    @property
    def active_embedding_label(self) -> str:
        settings = get_settings()
        prov = self._last_provider or _resolve_embedding_provider()
        if prov == "local":
            return settings.embedding_model
        if prov == "gemini":
            return "gemini:text-embedding-004"
        if prov == "openai":
            return "openai:text-embedding-3-small"
        return "tfidf-hashed-512 (lightweight)"

    @property
    def model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            settings = get_settings()
            logger.info("Loading local embedding model: %s", settings.embedding_model)
            self._model = SentenceTransformer(settings.embedding_model)
        return self._model

    @property
    def collection(self):
        if self._collection is None:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            settings = get_settings()
            self._client = chromadb.PersistentClient(
                path=str(settings.chroma_path),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            self._collection = self._client.get_or_create_collection(
                name=settings.chroma_collection,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def _load_json_store(self) -> List[Dict]:
        path = get_settings().vectors_json_path
        if self._json_cache is not None and self._json_loaded_path == path:
            return self._json_cache
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                self._json_cache = data if isinstance(data, list) else []
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning("Failed to read %s, starting empty: %s", path, exc)
                self._json_cache = []
        else:
            self._json_cache = []
        self._json_loaded_path = path
        return self._json_cache

    def _save_json_store(self, items: List[Dict]) -> None:
        path = get_settings().vectors_json_path
        path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
        self._json_cache = items
        self._json_loaded_path = path

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        settings = get_settings()
        provider = _resolve_embedding_provider()
        self._last_provider = provider

        if provider == "gemini":
            try:
                return _embed_gemini(texts, settings.gemini_api_key)
            except Exception as exc:
                logger.warning("Gemini embedding failed, falling back to tfidf: %s", exc)
                self._last_provider = "tfidf"
                return [_hashed_embed(t) for t in texts]

        if provider == "openai":
            try:
                return _embed_openai(texts, settings.openai_api_key)
            except Exception as exc:
                logger.warning("OpenAI embedding failed, falling back to tfidf: %s", exc)
                self._last_provider = "tfidf"
                return [_hashed_embed(t) for t in texts]

        if provider == "local":
            vectors = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            return vectors.tolist()

        return [_hashed_embed(t) for t in texts]

    def embed_query(self, query: str) -> List[float]:
        return self.embed_texts([query])[0]

    def extract_pdf_pages(self, pdf_path: Path) -> List[Tuple[int, str]]:
        """Extract text per page from a PDF file."""
        reader = PdfReader(str(pdf_path))
        pages: List[Tuple[int, str]] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append((idx, text))
        return pages

    def chunk_pages(
        self,
        pages: List[Tuple[int, str]],
        doc_id: str,
        filename: str,
        category: str,
    ) -> List[Document]:
        """Split extracted PDF pages into overlapping LangChain Documents."""
        settings = get_settings()
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", "• ", " ", ""],
            length_function=len,
        )

        page_docs = [
            Document(
                page_content=text,
                metadata={
                    "doc_id": doc_id,
                    "document_name": filename,
                    "category": category,
                    "page_number": page_no,
                },
            )
            for page_no, text in pages
        ]
        chunks = splitter.split_documents(page_docs)
        for i, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = i
        return chunks

    def index_pdf(
        self,
        pdf_path: Path,
        doc_id: str,
        filename: str,
        category: str,
    ) -> Tuple[int, int]:
        """PDF -> Extract text -> Chunk -> Embed -> Store vectors."""
        pages = self.extract_pdf_pages(pdf_path)
        if not pages:
            raise ValueError(
                "No extractable text found in PDF. Please upload a text-based PDF (not a scanned image)."
            )

        chunks = self.chunk_pages(pages, doc_id=doc_id, filename=filename, category=category)
        if not chunks:
            raise ValueError("PDF text could not be split into indexable chunks.")

        texts = [c.page_content for c in chunks]
        embeddings = self.embed_texts(texts)
        ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [c.metadata for c in chunks]

        if self.backend_mode == "json_numpy":
            items = [it for it in self._load_json_store() if it.get("metadata", {}).get("doc_id") != doc_id]
            for cid, text, emb, meta in zip(ids, texts, embeddings, metadatas):
                items.append(
                    {
                        "chunk_id": cid,
                        "text": text,
                        "embedding": emb,
                        "metadata": meta,
                    }
                )
            self._save_json_store(items)
        else:
            self.collection.upsert(
                ids=ids,
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas,
            )

        logger.info(
            "Indexed %s (%d pages, %d chunks) using %s / %s",
            filename,
            len(pages),
            len(chunks),
            self.backend_mode,
            self.active_embedding_label,
        )
        return len(pages), len(chunks)

    def delete_document_vectors(self, doc_id: str) -> None:
        """Delete all vector chunks belonging to a document."""
        if self.backend_mode == "json_numpy":
            items = [it for it in self._load_json_store() if it.get("metadata", {}).get("doc_id") != doc_id]
            self._save_json_store(items)
            return
        try:
            self.collection.delete(where={"doc_id": doc_id})
        except Exception as exc:
            logger.warning("Failed to delete vectors for doc_id=%s: %s", doc_id, exc)

    def count_chunks(self) -> int:
        if self.backend_mode == "json_numpy":
            return len(self._load_json_store())
        return int(self.collection.count())

    def get_all_chunks(self, category: Optional[str] = None) -> List[Dict]:
        """Fetch stored chunks for BM25 indexing."""
        if self.backend_mode == "json_numpy":
            items = self._load_json_store()
            if category:
                items = [it for it in items if it.get("metadata", {}).get("category") == category]
            return [
                {"chunk_id": it["chunk_id"], "text": it["text"], "metadata": it.get("metadata", {})}
                for it in items
            ]

        kwargs = {"include": ["documents", "metadatas"]}
        if category:
            kwargs["where"] = {"category": category}

        result = self.collection.get(**kwargs)
        ids = result.get("ids") or []
        docs = result.get("documents") or []
        metas = result.get("metadatas") or []
        return [
            {"chunk_id": cid, "text": text, "metadata": meta or {}}
            for cid, text, meta in zip(ids, docs, metas)
        ]

    def query_vectors(
        self,
        query_text: str,
        top_k: int,
        category: Optional[str] = None,
    ) -> List[Dict]:
        """Run cosine similarity search on the active vector store."""
        total = self.count_chunks()
        if total == 0:
            return []

        embedding = self.embed_query(query_text)

        if self.backend_mode == "json_numpy":
            items = self._load_json_store()
            if category:
                items = [it for it in items if it.get("metadata", {}).get("category") == category]
            if not items:
                return []

            q_vec = np.array(embedding, dtype=np.float32)
            scored: List[Dict] = []
            for it in items:
                d_vec = np.array(it["embedding"], dtype=np.float32)
                if d_vec.shape != q_vec.shape:
                    continue
                sim = float(np.dot(q_vec, d_vec))
                scored.append(
                    {
                        "chunk_id": it["chunk_id"],
                        "text": it["text"],
                        "metadata": it.get("metadata", {}),
                        "vector_score": max(0.0, min(1.0, sim)),
                    }
                )
            scored.sort(key=lambda x: x["vector_score"], reverse=True)
            return scored[:top_k]

        kwargs = {
            "query_embeddings": [embedding],
            "n_results": min(top_k, total),
            "include": ["documents", "metadatas", "distances"],
        }
        if category:
            kwargs["where"] = {"category": category}

        try:
            res = self.collection.query(**kwargs)
        except Exception as exc:
            logger.warning("Filtered vector query failed (%s); returning empty", exc)
            return []

        ids = (res.get("ids") or [[]])[0]
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]

        hits: List[Dict] = []
        for chunk_id, text, meta, dist in zip(ids, docs, metas, dists):
            similarity = max(0.0, min(1.0, 1.0 - float(dist)))
            hits.append(
                {
                    "chunk_id": chunk_id,
                    "text": text,
                    "metadata": meta or {},
                    "vector_score": similarity,
                }
            )
        return hits


embedding_service = EmbeddingService()
