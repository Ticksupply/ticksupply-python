"""Common models shared across the API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class BaseAPIModel(BaseModel):
    """Base model for all API responses.

    Configured to ignore extra fields for forward compatibility.
    """

    model_config = ConfigDict(extra="ignore")


class ErrorDetail(BaseAPIModel):
    """Error detail from API response body.

    The request ID for debugging is not in the body — it is returned in the
    ``X-Request-Id`` response header and surfaced on raised exceptions as
    ``APIError.request_id``.
    """

    code: str
    message: str
    details: dict[str, Any] | None = None


class ErrorResponse(BaseAPIModel):
    """Error response wrapper."""

    error: ErrorDetail
