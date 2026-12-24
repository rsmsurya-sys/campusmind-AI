"""
PDF Ingestion, Chunking, Embedding, and ChromaDB Vector Store Service.

Uses:
- pypdf for automatic text extraction from uploaded PDFs
- LangChain RecursiveCharacterTextSplitter for clean overlapping chunks
- Sentence Transformers (multilingual MiniLM by default) for EN + TA embeddings
- ChromaDB (persistent local storage) for vector similarity search
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

from app.config import get_settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Singleton-style service managing SentenceTransformer and ChromaDB."""

    def __init__(self) -> None:
        self._model: Optional[SentenceTransformer] = None
        self._client: Optional[chromadb.PersistentClient] = None
        self._collection = None

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            settings = get_settings()
            logger.info("Loading embedding model: %s", settings.embedding_model)
            self._model = SentenceTransformer(settings.embedding_model)
        return self._model

    @property
    def collection(self):
        if self._collection is None:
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

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        vectors = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return vectors.tolist()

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
        """
        Full ingestion flow:
        PDF -> Extract text -> Chunk -> Embed -> Store in ChromaDB.

        Returns:
            (pages_extracted, chunks_indexed)
        """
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

        self.collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        logger.info("Indexed %s (%d pages, %d chunks) into ChromaDB", filename, len(pages), len(chunks))
        return len(pages), len(chunks)

    def delete_document_vectors(self, doc_id: str) -> None:
        """Delete all vector chunks belonging to a document."""
        try:
            self.collection.delete(where={"doc_id": doc_id})
        except Exception as exc:
            logger.warning("Failed to delete vectors for doc_id=%s: %s", doc_id, exc)

    def count_chunks(self) -> int:
        return int(self.collection.count())

    def get_all_chunks(self, category: Optional[str] = None) -> List[Dict]:
        """Fetch stored chunks from ChromaDB for BM25 indexing."""
        kwargs = {"include": ["documents", "metadatas"]}
        if category:
            kwargs["where"] = {"category": category}

        result = self.collection.get(**kwargs)
        ids = result.get("ids") or []
        docs = result.get("documents") or []
        metas = result.get("metadatas") or []

        chunks: List[Dict] = []
        for chunk_id, text, meta in zip(ids, docs, metas):
            chunks.append(
                {
                    "chunk_id": chunk_id,
                    "text": text,
                    "metadata": meta or {},
                }
            )
        return chunks

    def query_vectors(
        self,
        query_text: str,
        top_k: int,
        category: Optional[str] = None,
    ) -> List[Dict]:
        """Run ChromaDB cosine similarity search."""
        total = self.count_chunks()
        if total == 0:
            return []

        embedding = self.embed_query(query_text)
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
            # Chroma cosine distance is in [0, 2]; convert to similarity in [0, 1]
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
