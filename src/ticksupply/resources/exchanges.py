"""Exchanges resource for catalog operations."""

from __future__ import annotations

import builtins
from typing import TYPE_CHECKING

from ticksupply.models.catalog import (
    Exchange,
    PaginatedDatastreams,
    PaginatedInstruments,
)
from ticksupply.resources.base import AsyncResource, SyncResource

if TYPE_CHECKING:
    from ticksupply._base import AsyncHTTPClient, SyncHTTPClient


class ExchangesResource(SyncResource):
    """Browse exchanges, instruments, and per-instrument datastreams.

    All list endpoints support cursor pagination via ``limit`` and
    ``page_token``. Pagination limits on this resource are ``max=1000,
    default=100`` (higher than the account-owned resources).

    To list datastreams for a whole exchange (without fixing an
    instrument), use :meth:`DatastreamsResource.list` with the
    ``exchange`` filter — e.g. ``client.datastreams.list(exchange="binance")``.

    Example:
        >>> for exchange in client.exchanges.list():
        ...     print(exchange.code, exchange.display_name)
        >>>
        >>> page = client.exchanges.list_instruments("binance", base="BTC")
        >>> for inst in page.items:
        ...     print(inst.symbol)
        >>>
        >>> streams = client.exchanges.list_datastreams(
        ...     "binance", "BTCUSDT", stream_type="trades"
        ... )
        >>> datastream_id = streams.items[0].datastream_id
    """

    def __init__(self, client: SyncHTTPClient) -> None:
        super().__init__(client)

    def list(self) -> builtins.list[Exchange]:
        """List all available exchanges."""
        response = self._client.get("/exchanges")
        return [Exchange.model_validate(item) for item in response.json()]

    def list_instruments(
        self,
        exchange: str,
        *,
        search: str | None = None,
        base: str | None = None,
        quote: str | None = None,
        instrument_type: str | None = None,
        limit: int = 100,
        page_token: str | None = None,
    ) -> PaginatedInstruments:
        """List instruments for an exchange with pagination.

        Args:
            search: Substring match on instrument symbol.
            instrument_type: E.g. ``spot``, ``perpetual``, ``futures``, ``option``.
            limit: Max 1000, default 100.
        """
        response = self._client.get(
            f"/exchanges/{exchange}/instruments",
            params={
                "search": search,
                "base": base,
                "quote": quote,
                "instrument_type": instrument_type,
                "limit": limit,
                "page_token": page_token,
            },
        )
        return PaginatedInstruments.model_validate(response.json())

    def list_datastreams(
        self,
        exchange: str,
        instrument: str,
        *,
        stream_type: str | None = None,
        wire_format: str | None = None,
        limit: int = 100,
        page_token: str | None = None,
    ) -> PaginatedDatastreams:
        """List datastreams for a single exchange + instrument.

        Args:
            limit: Max 1000, default 100.
        """
        response = self._client.get(
            f"/exchanges/{exchange}/instruments/{instrument}/datastreams",
            params={
                "stream_type": stream_type,
                "wire_format": wire_format,
                "limit": limit,
                "page_token": page_token,
            },
        )
        return PaginatedDatastreams.model_validate(response.json())


class AsyncExchangesResource(AsyncResource):
    """Browse exchanges, instruments, and per-instrument datastreams.

    All list endpoints support cursor pagination via ``limit`` and
    ``page_token``. Pagination limits on this resource are ``max=1000,
    default=100`` (higher than the account-owned resources).

    To list datastreams for a whole exchange (without fixing an
    instrument), use :meth:`AsyncDatastreamsResource.list` with the
    ``exchange`` filter — e.g. ``await client.datastreams.list(exchange="binance")``.

    Example:
        >>> for exchange in await client.exchanges.list():
        ...     print(exchange.code, exchange.display_name)
        >>>
        >>> page = await client.exchanges.list_instruments("binance", base="BTC")
        >>> for inst in page.items:
        ...     print(inst.symbol)
        >>>
        >>> streams = await client.exchanges.list_datastreams(
        ...     "binance", "BTCUSDT", stream_type="trades"
        ... )
        >>> datastream_id = streams.items[0].datastream_id
    """

    def __init__(self, client: AsyncHTTPClient) -> None:
        super().__init__(client)

    async def list(self) -> builtins.list[Exchange]:
        """List all available exchanges."""
        response = await self._client.get("/exchanges")
        return [Exchange.model_validate(item) for item in response.json()]

    async def list_instruments(
        self,
        exchange: str,
        *,
        search: str | None = None,
        base: str | None = None,
        quote: str | None = None,
        instrument_type: str | None = None,
        limit: int = 100,
        page_token: str | None = None,
    ) -> PaginatedInstruments:
        """List instruments for an exchange with pagination.

        Args:
            search: Substring match on instrument symbol.
            instrument_type: E.g. ``spot``, ``perpetual``, ``futures``, ``option``.
            limit: Max 1000, default 100.
        """
        response = await self._client.get(
            f"/exchanges/{exchange}/instruments",
            params={
                "search": search,
                "base": base,
                "quote": quote,
                "instrument_type": instrument_type,
                "limit": limit,
                "page_token": page_token,
            },
        )
        return PaginatedInstruments.model_validate(response.json())

    async def list_datastreams(
        self,
        exchange: str,
        instrument: str,
        *,
        stream_type: str | None = None,
        wire_format: str | None = None,
        limit: int = 100,
        page_token: str | None = None,
    ) -> PaginatedDatastreams:
        """List datastreams for a single exchange + instrument.

        Args:
            limit: Max 1000, default 100.
        """
        response = await self._client.get(
            f"/exchanges/{exchange}/instruments/{instrument}/datastreams",
            params={
                "stream_type": stream_type,
                "wire_format": wire_format,
                "limit": limit,
                "page_token": page_token,
            },
        )
        return PaginatedDatastreams.model_validate(response.json())
