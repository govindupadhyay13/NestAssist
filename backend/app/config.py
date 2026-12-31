import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent
IS_VERCEL = bool(os.environ.get("VERCEL"))
DEFAULT_DATA_DIR = Path("/tmp/nestassist") if IS_VERCEL else (BASE_DIR / "data")


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    app_name: str = "NestAssist API"
    app_version: str = "1.0.0"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-helium"
    embedding_model: str = "models/gemini-embedding-001"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    knowledge_base_dir: str = str(DEFAULT_DATA_DIR / "knowledge_base")
    chroma_persist_dir: str = str(DEFAULT_DATA_DIR / "chroma_db")
    max_upload_size_mb: int = 10
    chunk_tokens: int = 500
    chunk_overlap_tokens: int = 80
    top_k_results: int = 4
    rag_relevance_threshold: float = 0.25

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def has_gemini_key(self) -> bool:
        key = self.gemini_api_key.strip()
        return bool(key and key != "your_gemini_api_key_here")


settings = Settings()
