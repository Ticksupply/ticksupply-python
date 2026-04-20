"""Synchronous Ticksupply API client."""

from __future__ import annotations

from typing import Any

from ticksupply._base import ClientConfig, SyncHTTPClient
from ticksupply.resources.availability import AvailabilityResource
from ticksupply.resources.billing import BillingResource
from ticksupply.resources.datastreams import DatastreamsResource
from ticksupply.resources.exchanges import ExchangesResource
from ticksupply.resources.export_schemas import ExportSchemasResource
from ticksupply.resources.exports import ExportsResource
from ticksupply.resources.subscriptions import SubscriptionsResource


class Client:
    """Synchronous client for the Ticksupply API.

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
        >>> from ticksupply import Client
        >>> with Client() as client:
        ...     for exchange in client.exchanges.list():
        ...         print(exchange.code)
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
        self._http_client = SyncHTTPClient(self._config)

        self._exchanges = ExchangesResource(self._http_client)
        self._datastreams = DatastreamsResource(self._http_client)
        self._subscriptions = SubscriptionsResource(self._http_client)
        self._exports = ExportsResource(self._http_client)
        self._export_schemas = ExportSchemasResource(self._http_client)
        self._availability = AvailabilityResource(self._http_client)
        self._billing = BillingResource(self._http_client)

    @property
    def exchanges(self) -> ExchangesResource:
        """Browse exchanges, instruments, and per-instrument datastreams."""
        return self._exchanges

    @property
    def datastreams(self) -> DatastreamsResource:
        """Query all datastreams with optional filters."""
        return self._datastreams

    @property
    def subscriptions(self) -> SubscriptionsResource:
        """Create and manage data stream subscriptions."""
        return self._subscriptions

    @property
    def exports(self) -> ExportsResource:
        """Create and download historical-data exports."""
        return self._exports

    @property
    def export_schemas(self) -> ExportSchemasResource:
        """Manage custom column schemas used by CSV exports."""
        return self._export_schemas

    @property
    def availability(self) -> AvailabilityResource:
        """Query what historical data has been collected for a datastream."""
        return self._availability

    @property
    def billing(self) -> BillingResource:
        """Inspect account billing state and current-period usage."""
        return self._billing

    def close(self) -> None:
        """Close the underlying HTTP client. Not needed with a context manager."""
        self._http_client.close()

    def __enter__(self) -> Client:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
