"""Asynchronous Ticksupply API client."""

from __future__ import annotations

from typing import Any

from ticksupply._base import AsyncHTTPClient, ClientConfig
from ticksupply.resources.availability import AsyncAvailabilityResource
from ticksupply.resources.billing import AsyncBillingResource
from ticksupply.resources.datastreams import AsyncDatastreamsResource
from ticksupply.resources.exchanges import AsyncExchangesResource
from ticksupply.resources.export_schemas import AsyncExportSchemasResource
from ticksupply.resources.exports import AsyncExportsResource
from ticksupply.resources.subscriptions import AsyncSubscriptionsResource


class AsyncClient:
    """Asynchronous client for the Ticksupply API.

    Exposes seven resource namespaces: ``exchanges``, ``datastreams``,
    ``subscriptions``, ``exports``, ``export_schemas``, ``availability``,
    ``billing``. See each resource class for usage.

    Args:
        api_key: Falls back to ``TICKSUPPLY_API_KEY`` environment variable.
        base_url: Defaults to ``https://api.ticksupply.com/v1``.
        timeout: Request timeout in seconds. Defaults to 30.
        max_retries: Retry count for network errors and 429s. Defaults to 3;
            set to 0 to disable.

    Example:
        >>> import asyncio
        >>> from ticksupply import AsyncClient
        >>> async def main():
        ...     async with AsyncClient() as client:
        ...         for exchange in await client.exchanges.list():
        ...             print(exchange.code)
        >>> asyncio.run(main())
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        config_kwargs: dict[str, Any] = {}
        if api_key is not None:
            config_kwargs["api_key"] = api_key
        if base_url is not None:
            config_kwargs["base_url"] = base_url
        if timeout is not None:
            config_kwargs["timeout"] = timeout
        if max_retries is not None:
            config_kwargs["max_retries"] = max_retries

        self._config = ClientConfig(**config_kwargs)
        self._http_client = AsyncHTTPClient(self._config)

        self._exchanges = AsyncExchangesResource(self._http_client)
        self._datastreams = AsyncDatastreamsResource(self._http_client)
        self._subscriptions = AsyncSubscriptionsResource(self._http_client)
        self._exports = AsyncExportsResource(self._http_client)
        self._export_schemas = AsyncExportSchemasResource(self._http_client)
        self._availability = AsyncAvailabilityResource(self._http_client)
        self._billing = AsyncBillingResource(self._http_client)

    @property
    def exchanges(self) -> AsyncExchangesResource:
        """Browse exchanges, instruments, and per-instrument datastreams."""
        return self._exchanges

    @property
    def datastreams(self) -> AsyncDatastreamsResource:
        """Query all datastreams with optional filters."""
        return self._datastreams

    @property
    def subscriptions(self) -> AsyncSubscriptionsResource:
        """Create and manage data stream subscriptions."""
        return self._subscriptions

    @property
    def exports(self) -> AsyncExportsResource:
        """Create and download historical-data exports."""
        return self._exports

    @property
    def export_schemas(self) -> AsyncExportSchemasResource:
        """Manage custom column schemas used by CSV exports."""
        return self._export_schemas

    @property
    def availability(self) -> AsyncAvailabilityResource:
        """Query what historical data has been collected for a datastream."""
        return self._availability

    @property
    def billing(self) -> AsyncBillingResource:
        """Inspect account billing state and current-period usage."""
        return self._billing

    async def close(self) -> None:
        """Close the underlying HTTP client. Not needed with an async context manager."""
        await self._http_client.close()

    async def __aenter__(self) -> AsyncClient:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()
