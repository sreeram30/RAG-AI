"""
Pydantic schemas for application settings.
"""

from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class VLLMSettings(BaseModel):
    """Configuration for the vLLM backend."""
    base_url: str = Field(..., description="vLLM server base URL (e.g., http://localhost:8001/v1)")
    api_key: str = Field(..., description="API key for vLLM (use 'EMPTY' if not required)")
    model: str = Field(..., description="Model name to use")
    max_tokens: int = Field(2048, ge=1, le=8192)
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    system_prompt: str = Field("You are CloudHalo AI, a helpful assistant.", description="Default system instructions")


class AppSettings(BaseModel):
    """General application settings."""
    app_name: str
    app_version: str
    debug: bool
    cors_origins: List[str]


class SettingsUpdate(BaseModel):
    """Payload for updating settings."""
    vllm_api_key: Optional[str] = None
    vllm_base_url: Optional[str] = None
    vllm_model: Optional[str] = None
    vllm_max_tokens: Optional[int] = None
    vllm_temperature: Optional[float] = None
    vllm_system_prompt: Optional[str] = None
