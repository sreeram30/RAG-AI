"""
Settings router – endpoints to view and manage application configuration.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from app.core.config import settings
from app.schemas.settings import VLLMSettings, AppSettings, SettingsUpdate

router = APIRouter(tags=["Settings"])


@router.get("/settings", response_model=AppSettings, summary="Get general app settings")
async def get_app_settings():
    """Returns general application metadata and CORS config."""
    return AppSettings(
        app_name=settings.APP_NAME,
        app_version=settings.APP_VERSION,
        debug=settings.DEBUG,
        cors_origins=settings.CORS_ORIGINS,
    )


@router.get("/settings/vllm", response_model=VLLMSettings, summary="Get vLLM configuration")
async def get_vllm_settings():
    """Returns the current vLLM configuration (API Key is masked)."""
    return VLLMSettings(
        base_url=settings.VLLM_BASE_URL,
        api_key="***" if settings.VLLM_API_KEY != "EMPTY" else "EMPTY",
        model=settings.VLLM_MODEL,
        max_tokens=settings.VLLM_MAX_TOKENS,
        temperature=settings.VLLM_TEMPERATURE,
        system_prompt=settings.VLLM_SYSTEM_PROMPT,
    )


@router.patch("/settings/vllm", response_model=VLLMSettings, summary="Update vLLM configuration")
async def update_vllm_settings(update: SettingsUpdate):
    """
    Update vLLM settings at runtime.
    Note: These changes are held in memory and will reset if the server restarts
    unless they are also written to the .env file.
    """
    if update.vllm_api_key is not None:
        settings.VLLM_API_KEY = update.vllm_api_key
    if update.vllm_base_url is not None:
        settings.VLLM_BASE_URL = update.vllm_base_url
    if update.vllm_model is not None:
        settings.VLLM_MODEL = update.vllm_model
    if update.vllm_max_tokens is not None:
        settings.VLLM_MAX_TOKENS = update.vllm_max_tokens
    if update.vllm_temperature is not None:
        settings.VLLM_TEMPERATURE = update.vllm_temperature
    if update.vllm_system_prompt is not None:
        settings.VLLM_SYSTEM_PROMPT = update.vllm_system_prompt

    # In a real app, you might want to re-initialize the vLLM client here
    # or clear the cached client in chat_service.
    from app.services import chat_service
    chat_service._client = None 

    return await get_vllm_settings()
