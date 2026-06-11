"""Error model, ApiError exception, and FastAPI exception handlers.

Every non-2xx response from this API is serialized to the standard error
envelope:

    {
      "error": {
        "code": "<code>",
        "message": "<human-readable>",
        "details": { ... },
        "request_id": "req_..."
      }
    }

Reserved codes:
  validation_error  400
  not_found         404
  rate_limited      429
  pipeline_unavailable  503
  internal_error    500
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """Raise this from any router to return a structured API error response.

    Args:
        code: One of the reserved error codes.
        message: Human-readable explanation for API consumers.
        status_code: HTTP status to return (defaults derived from code).
        details: Optional mapping with additional context.
    """

    _CODE_TO_STATUS: dict[str, int] = {
        "validation_error": status.HTTP_400_BAD_REQUEST,
        "not_found": status.HTTP_404_NOT_FOUND,
        "rate_limited": status.HTTP_429_TOO_MANY_REQUESTS,
        "pipeline_unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
        "internal_error": status.HTTP_500_INTERNAL_SERVER_ERROR,
    }

    def __init__(
        self,
        code: str,
        message: str,
        *,
        status_code: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code or self._CODE_TO_STATUS.get(code, 500)
        self.details = details


def _build_envelope(
    code: str,
    message: str,
    request_id: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": request_id,
        }
    }


def _get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "req_unknown")


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    """Handle ApiError exceptions raised from routers."""
    request_id = _get_request_id(request)
    logger.warning(
        "ApiError [%s] %s %s -> %s: %s",
        request_id,
        request.method,
        request.url.path,
        exc.code,
        exc.message,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=_build_envelope(exc.code, exc.message, request_id, exc.details),
    )


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic v2 request validation errors with the standard envelope."""
    request_id = _get_request_id(request)
    errors = exc.errors()
    first = errors[0] if errors else {}
    field = ".".join(str(loc) for loc in first.get("loc", []))
    received = first.get("input")
    message = first.get("msg", "Request validation failed")
    logger.warning(
        "ValidationError [%s] %s %s: field=%r received=%r",
        request_id,
        request.method,
        request.url.path,
        field,
        received,
    )
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=_build_envelope(
            "validation_error",
            message,
            request_id,
            {"field": field, "received": received, "all_errors": errors},
        ),
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler for unexpected exceptions."""
    request_id = _get_request_id(request)
    logger.exception(
        "Internal error [%s] %s %s",
        request_id,
        request.method,
        request.url.path,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_build_envelope(
            "internal_error",
            "An unexpected internal error occurred. Check server logs.",
            request_id,
        ),
    )
