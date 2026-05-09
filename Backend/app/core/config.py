"""
Application-wide configuration loaded from environment / .env file.
Uses pydantic-settings for type-safe, validated config.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings object – values come from .env or OS environment."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        return init_settings, dotenv_settings, env_settings, file_secret_settings

    # ── Application ──
    APP_NAME: str = "CloudHalo API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # ── Server ──
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ── CORS ──
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # ── Database (placeholder) ──
    # DATABASE_URL: str = ""

    # ── LLM Configuration ──
    LLM_BACKEND: str = "ollama"  # "ollama" or "llama-cpp"
    LLM_MODEL: str = "phi3.5"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLAMA_CPP_MODEL_PATH: str = ""  # Path to local .gguf file if using llama-cpp
    LLM_MAX_TOKENS: int = 2048
    LLM_TEMPERATURE: float = 0.7
    LLM_SYSTEM_PROMPT: str = (
        "You are CloudHalo AI, a helpful, friendly, and knowledgeable assistant. "
        "You provide clear, concise, and accurate answers."
    )

    # ── vLLM / OpenAI-compatible Configuration (legacy/fallback) ──
    VLLM_BASE_URL: str = "https://api.openai.com/v1"
    VLLM_API_KEY: str = "EMPTY"
    VLLM_MODEL: str = "gpt-4o-mini"
    VLLM_MAX_TOKENS: int = 2048
    VLLM_TEMPERATURE: float = 0.7
    VLLM_SYSTEM_PROMPT: str = LLM_SYSTEM_PROMPT

    # ── Pinecone / RAG Configuration ──
    USE_PINECONE: bool = True
    PINECONE_API_KEY: str | None = None
    PINECONE_ENVIRONMENT: str | None = None
    PINECONE_INDEX_NAME: str = "cloudhalo-knowledge"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # ── Secrets ──
    # SECRET_KEY: str = "change-me"


# Singleton – import this everywhere
settings = Settings()
