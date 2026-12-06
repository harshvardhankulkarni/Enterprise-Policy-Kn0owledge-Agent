"""Runtime configuration, read from environment variables (prefix KA_)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="KA_", env_file=".env", extra="ignore")

    # Storage: "memory" (no database, for tests and quick demo) or "postgres".
    store: str = "memory"
    database_url: str = "postgresql://knowledge_app:knowledge_app@localhost:5432/knowledge"
    # Owner/superuser connection used only for migrations and seeding (bypasses RLS).
    admin_database_url: str | None = None

    # Authentication. demo_mode enables locally signed demo identities.
    demo_mode: bool = True
    demo_signing_key: str = "dev-only-change-me-dev-only-change-me"
    token_ttl_seconds: int = 3600
    oidc_issuer: str | None = None
    oidc_audience: str | None = None
    oidc_jwks_url: str | None = None
    oidc_tenant_claim: str = "tenant"

    # Retrieval
    embedding_provider: str = "hashing"  # hashing | openai_compatible
    embedding_dim: int = 384
    embedding_base_url: str = "http://localhost:11434/v1"
    embedding_model: str = "nomic-embed-text"
    chunk_strategy: str = "section"  # section | fixed | sliding
    chunk_size: int = 700
    chunk_overlap: int = 120
    retrieval_mode: str = "hybrid"  # semantic | keyword | hybrid
    top_k: int = 5
    min_evidence_score: float = 0.6

    # Answer generation: "extractive" (offline, deterministic) or "adk" (Google ADK LlmAgent).
    llm_provider: str = "extractive"
    llm_model: str = "gemini-2.5-flash"  # or e.g. "ollama_chat/llama3.1" through LiteLLM

    corpus_dir: Path = REPO_ROOT / "data" / "corpus"
    seed_file: Path = REPO_ROOT / "data" / "seed.json"
    upload_dir: Path = REPO_ROOT / "var" / "uploads"
    eval_report: Path = REPO_ROOT / "reports" / "benchmark.json"
    cors_origins: str = "http://localhost:5173,http://localhost:8080"


@lru_cache
def get_settings() -> Settings:
    return Settings()
