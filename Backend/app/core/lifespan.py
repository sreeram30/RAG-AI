"""
Application lifespan events (startup / shutdown).
Use this to initialise DB pools, caches, ML models, etc.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs on startup before the first request and on shutdown after the last."""
    # ── Startup ──
    logger.info("🚀  CloudHalo API starting up …")
    # TODO: Initialise database connection pool
    # TODO: Load any ML models / caches

    yield  # ← application runs here

    # ── Shutdown ──
    logger.info("🛑  CloudHalo API shutting down …")
    # TODO: Close DB pool, flush caches, etc.
