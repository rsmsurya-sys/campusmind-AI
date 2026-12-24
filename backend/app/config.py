"""Application configuration loaded from environment variables (.env)."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Server
    app_name: str = "CampusMind AI"
    app_env: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = (
        "http://localhost:5500,http://127.0.0.1:5500,"
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:8000,http://127.0.0.1:8000"
    )

    # Admin Security (CHANGE credentials in production!)
    admin_username: str = "admin"
    admin_password: str = "MCE"
    admin_api_key: str = "campusmind-admin-change-me"
    admin_token_ttl_hours: int = 12

    # Upload Security
    max_upload_size_mb: int = 10
    upload_dir: str = "./uploads"

    # Persistent Storage Paths
    data_dir: str = "./data"
    sqlite_db_path: str = "./data/campusmind.db"
    chroma_db_path: str = "./data/chroma_db"
    chroma_collection: str = "campusmind_docs"

    # Embedding & Retrieval
    # vector_store_backend: "chroma" (AWS EC2 / full) | "json_numpy" (lightweight Render 512MB)
    vector_store_backend: str = "chroma"
    # embedding_provider: "local" | "gemini" | "openai" | "tfidf" | "auto"
    embedding_provider: str = "local"
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    vector_json_path: str = "./data/vectors.json"
    auto_seed_on_empty: bool = False
    chunk_size: int = 600
    chunk_overlap: int = 120
    top_k_vector: int = 8
    top_k_bm25: int = 8
    top_k_final: int = 4
    min_relevance_score: float = 0.32
    use_cross_encoder: bool = False
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # LLM Configuration
    llm_provider: str = "extractive"  # extractive | openai | gemini | ollama
    llm_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.1
    openai_api_key: str = ""
    gemini_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    # AWS S3 (Optional, uses EC2 IAM Role — never hardcode AWS keys)
    use_s3: bool = False
    s3_bucket_name: str = "campusmind-ai-documents"
    s3_prefix: str = "documents/"
    aws_region: str = "ap-south-1"

    def resolve_path(self, raw_path: str) -> Path:
        path = Path(raw_path)
        if not path.is_absolute():
            path = (BACKEND_ROOT / path).resolve()
        return path

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["http://localhost:5500", "http://127.0.0.1:5500"]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        path = self.resolve_path(self.upload_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def data_path(self) -> Path:
        path = self.resolve_path(self.data_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def sqlite_path(self) -> Path:
        path = self.resolve_path(self.sqlite_db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def chroma_path(self) -> Path:
        path = self.resolve_path(self.chroma_db_path)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def vectors_json_path(self) -> Path:
        path = self.resolve_path(self.vector_json_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
