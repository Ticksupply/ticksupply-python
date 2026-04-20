"""Base client implementation with HTTP handling, auth, and retry logic."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from ticksupply.exceptions import (
    NetworkError,
    RateLimitError,
    ServerError,
    raise_for_error_response,
)
from ticksupply.models.common import ErrorResponse

T = TypeVar("T", bound=BaseModel)

# Default configuration
DEFAULT_BASE_URL = "https://api.ticksupply.com/v1"
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 3
ENV_API_KEY = "TICKSUPPLY_API_KEY"


@dataclass
class ClientConfig:
    """Configuration for the Ticksupply client.

    Attributes:
        api_key: API key for authentication. If not provided, reads from
            TICKSUPPLY_API_KEY environment variable.
        base_url: Base URL for the API. Defaults to https://api.ticksupply.com/v1.
        timeout: Request timeout in seconds. Defaults to 30.
        max_retries: Maximum number of retries for failed requests. Defaults to 3.
            Set to 0 to disable retries.
    """

    api_key: str | None = None
    base_url: str = DEFAULT_BASE_URL
    timeout: float = DEFAULT_TIMEOUT
    max_retries: int = DEFAULT_MAX_RETRIES

    def __post_init__(self) -> None:
        # Read API key from environment if not provided
        if self.api_key is None:
            self.api_key = os.environ.get(ENV_API_KEY)

        if not self.api_key:
            raise ValueError(
                f"API key is required. Provide it directly or set {ENV_API_KEY} environment variable."
            )


def datetime_to_nanoseconds(dt: datetime) -> int:
    """Convert a datetime to nanoseconds since Unix epoch (UTC if naive)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1_000_000_000)


def encode_timestamp(value: datetime | int | str) -> str:
    """Encode a user-supplied timestamp for the API.

    Accepts:
    - ``datetime`` — converted to nanoseconds-since-epoch string (UTC if naive).
    - ``int`` — treated as nanoseconds-since-epoch; returned as a string to
      preserve precision across JSON.
    - ``str`` — passed through verbatim. Caller is responsible for supplying
      either an ISO 8601 datetime or a nanosecond string the API accepts.
    """
    if isinstance(value, datetime):
        return str(datetime_to_nanoseconds(value))
    if isinstance(value, bool):  # bool is a subclass of int; reject explicitly
        raise TypeError("Timestamp must be datetime, int, or str, not bool")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return value
    raise TypeError(
        f"Timestamp must be datetime, int (nanoseconds), or str; got {type(value).__name__}"
    )


def build_idempotency_header(key: str | None) -> dict[str, str] | None:
    """Return an ``Idempotency-Key`` header dict if a key is provided."""
    if key is None:
        return None
    return {"Idempotency-Key": key}


class BaseHTTPClient:
    """Base HTTP client with common functionality for sync and async clients."""

    def __init__(self, config: ClientConfig) -> None:
        self._config = config

    def _get_headers(self) -> dict[str, str]:
        """Get default headers for API requests."""
        return {
            "X-Api-Key": self._config.api_key or "",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _handle_response_error(self, response: httpx.Response) -> None:
        """Handle error responses from the API.

        Args:
            response: HTTP response object.

        Raises:
            APIError: Appropriate subclass based on the error.
        """
        if response.is_success:
            return

        request_id = response.headers.get("X-Request-Id")

        # Try to parse error response
        try:
            error_data = response.json()
            error_response = ErrorResponse.model_validate(error_data)
            error = error_response.error

            # Get retry-after header for rate limiting
            retry_after: int | None = None
            if response.status_code == 429:
                retry_after_header = response.headers.get("Retry-After")
                if retry_after_header:
                    try:
                        retry_after = int(retry_after_header)
                    except ValueError:
                        pass

            raise_for_error_response(
                http_status=response.status_code,
                code=error.code,
                message=error.message,
                request_id=request_id,
                details=error.details,
                retry_after=retry_after,
            )
        except (ValueError, KeyError):
            # Could not parse error response, create generic error
            raise_for_error_response(
                http_status=response.status_code,
                code="unknown",
                message=response.text or f"HTTP {response.status_code}",
                request_id=request_id,
            )

    def _build_url(self, path: str) -> str:
        """Build the full request URL from an API path."""
        base = self._config.base_url.rstrip("/")
        path = path.lstrip("/")
        return f"{base}/{path}"


class SyncHTTPClient(BaseHTTPClient):
    """Synchronous HTTP client."""

    def __init__(self, config: ClientConfig) -> None:
        super().__init__(config)
        self._client: httpx.Client | None = None
        self._closed = False

    def _get_client(self) -> httpx.Client:
        """Get or create the HTTP client."""
        if self._client is None:
            self._client = httpx.Client(
                headers=self._get_headers(),
                timeout=self._config.timeout,
            )
        return self._client

    def close(self) -> None:
        """Close the HTTP client."""
        if self._client is not None:
            self._client.close()
            self._client = None
        self._closed = True

    def __enter__(self) -> SyncHTTPClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _make_request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_data: Any = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make an HTTP request without retry logic."""
        if self._closed:
            raise RuntimeError("Client is closed; create a new instance.")
        client = self._get_client()
        url = self._build_url(path)

        # Filter out None values from params
        if params:
            params = {k: v for k, v in params.items() if v is not None}

        # Filter out None values from headers
        request_headers: dict[str, str] | None = None
        if headers:
            request_headers = {k: v for k, v in headers.items() if v is not None}
            if not request_headers:
                request_headers = None

        try:
            response = client.request(
                method=method,
                url=url,
                params=params,
                json=json_data,
                headers=request_headers,
            )
            self._handle_response_error(response)
            return response
        except httpx.RequestError as e:
            raise NetworkError(f"Request failed: {e}", cause=e) from e

    def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_data: Any = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make an HTTP request with retry logic.

        Raises:
            APIError: On API errors.
            NetworkError: On network errors.
        """
        if self._config.max_retries > 0:
            return self._request_with_retry(method, path, params, json_data, headers)
        return self._make_request(method, path, params, json_data, headers)

    def _request_with_retry(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_data: Any = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make request with retry logic using tenacity."""

        @retry(
            stop=stop_after_attempt(self._config.max_retries + 1),
            wait=wait_exponential_jitter(initial=1, max=60, jitter=5),
            retry=retry_if_exception_type((NetworkError, RateLimitError, ServerError)),
            reraise=True,
        )
        def _do_request() -> httpx.Response:
            return self._make_request(method, path, params, json_data, headers)

        return _do_request()

    def get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make a GET request."""
        return self.request("GET", path, params=params, headers=headers)

    def post(
        self,
        path: str,
        json_data: Any = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make a POST request."""
        return self.request("POST", path, params=params, json_data=json_data, headers=headers)

    def put(
        self,
        path: str,
        json_data: Any = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make a PUT request."""
        return self.request("PUT", path, params=params, json_data=json_data, headers=headers)

    def delete(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make a DELETE request."""
        return self.request("DELETE", path, params=params, headers=headers)


class AsyncHTTPClient(BaseHTTPClient):
    """Asynchronous HTTP client."""

    def __init__(self, config: ClientConfig) -> None:
        super().__init__(config)
        self._client: httpx.AsyncClient | None = None
        self._closed = False

    def _get_client(self) -> httpx.AsyncClient:
        """Get or create the async HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                headers=self._get_headers(),
                timeout=self._config.timeout,
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None
        self._closed = True

    async def __aenter__(self) -> AsyncHTTPClient:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    async def _make_request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_data: Any = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make an HTTP request without retry logic."""
        if self._closed:
            raise RuntimeError("Client is closed; create a new instance.")
        client = self._get_client()
        url = self._build_url(path)

        # Filter out None values from params
        if params:
            params = {k: v for k, v in params.items() if v is not None}

        request_headers: dict[str, str] | None = None
        if headers:
            request_headers = {k: v for k, v in headers.items() if v is not None}
            if not request_headers:
                request_headers = None

        try:
            response = await client.request(
                method=method,
                url=url,
                params=params,
                json=json_data,
                headers=request_headers,
            )
            self._handle_response_error(response)
            return response
        except httpx.RequestError as e:
            raise NetworkError(f"Request failed: {e}", cause=e) from e

    async def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_data: Any = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make an HTTP request with retry logic.

        Raises:
            APIError: On API errors.
            NetworkError: On network errors.
        """
        if self._config.max_retries > 0:
            return await self._request_with_retry(method, path, params, json_data, headers)
        return await self._make_request(method, path, params, json_data, headers)

    async def _request_with_retry(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_data: Any = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make request with retry logic using tenacity."""

        @retry(
            stop=stop_after_attempt(self._config.max_retries + 1),
            wait=wait_exponential_jitter(initial=1, max=60, jitter=5),
            retry=retry_if_exception_type((NetworkError, RateLimitError, ServerError)),
            reraise=True,
        )
        async def _do_request() -> httpx.Response:
            return await self._make_request(method, path, params, json_data, headers)

        return await _do_request()

    async def get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make a GET request."""
        return await self.request("GET", path, params=params, headers=headers)

    async def post(
        self,
        path: str,
        json_data: Any = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make a POST request."""
        return await self.request("POST", path, params=params, json_data=json_data, headers=headers)

    async def put(
        self,
        path: str,
        json_data: Any = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make a PUT request."""
        return await self.request("PUT", path, params=params, json_data=json_data, headers=headers)

    async def delete(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Make a DELETE request."""
        return await self.request("DELETE", path, params=params, headers=headers)
