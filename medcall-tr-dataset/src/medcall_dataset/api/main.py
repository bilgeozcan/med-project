"""FastAPI application factory for MedCall-TR.

Usage:
    uvicorn medcall_dataset.api.main:app --reload --port 8000

NOTE: No authentication is implemented. This thesis demo should run locally or
behind a trusted deployment boundary. All endpoints are publicly accessible.

NOTE: The RAG pipeline singleton is lazy-loaded on first request (see deps.py).
The server starts and health/meta endpoints respond even when indexes are not
built yet; RAG, dataset, and evaluation endpoints return 503 in that case.
"""

from __future__ import annotations

import logging
import os
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from medcall_dataset.api.errors import (
    ApiError,
    api_error_handler,
    unhandled_error_handler,
    validation_error_handler,
)
from medcall_dataset.api.routers import dataset, embeddings, evaluation, health, jobs, rag

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""

    application = FastAPI(
        title="MedCall-TR API",
        version="0.1.0",
        description=(
            "HTTP wrapper around the MedCall-TR dataset pipeline. "
            "Exposes RAG inference, dataset browsing, evaluation metrics, and job management."
        ),
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    # Allow the Next.js dev server (configurable via WEB_ORIGIN env var).
    web_origin = os.environ.get("WEB_ORIGIN", "http://localhost:3000")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[web_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def _request_id_middleware(request: Request, call_next):  # type: ignore[return]
        request_id = f"req_{uuid.uuid4().hex[:16]}"
        request.state.request_id = request_id
        logger.debug("request %s %s [%s]", request.method, request.url.path, request_id)
        response = await call_next(request)
        response.headers["X-Request-Id"] = request_id
        return response

    application.add_exception_handler(ApiError, api_error_handler)  # type: ignore[arg-type]
    application.add_exception_handler(RequestValidationError, validation_error_handler)  # type: ignore[arg-type]
    application.add_exception_handler(Exception, unhandled_error_handler)

    application.include_router(health.router, prefix="/api", tags=["health"])
    application.include_router(rag.router, prefix="/api", tags=["rag"])
    application.include_router(dataset.router, prefix="/api", tags=["dataset"])
    application.include_router(evaluation.router, prefix="/api", tags=["evaluation"])
    application.include_router(jobs.router, prefix="/api", tags=["jobs"])
    application.include_router(embeddings.router, prefix="/api", tags=["embeddings"])

    logger.info(
        "MedCall-TR API ready (mock_llm=%s, web_origin=%s)",
        os.environ.get("MOCK_LLM", "false"),
        web_origin,
    )
    return application


app = create_app()
