"""Datastreams resource for catalog operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ticksupply.models.catalog import PaginatedDatastreams
from ticksupply.resources.base import AsyncResource, SyncResource

if TYPE_CHECKING:
    from ticksupply._base import AsyncHTTPClient, SyncHTTPClient


class DatastreamsResource(SyncResource):
    """Query all datastreams with optional filters.

    Use this when you want to filter datastreams across exchanges and
    instruments in one call. For a single exchange + instrument, prefer
    :meth:`ExchangesResource.list_datastreams`.

    Pagination limits: ``max=1000, default=100``.

    Example:
        >>> page = client.datastreams.list(
        ...     exchange="binance", stream_type="trades"
        ... )
        >>> for ds in page.items:
        ...     print(ds.datastream_id, ds.instrument)
    """

    def __init__(self, client: SyncHTTPClient) -> None:
        super().__init__(client)

    def list(
        self,
        *,
        exchange: str | None = None,
        instrument: str | None = None,
        stream_type: str | None = None,
        wire_format: str | None = None,
        limit: int = 100,
        page_token: str | None = None,
    ) -> PaginatedDatastreams:
        """List datastreams with optional filters.

        Args:
            limit: Max 1000, default 100.
        """
        response = self._client.get(
            "/datastreams",
            params={
                "exchange": exchange,
                "instrument": instrument,
                "stream_type": stream_type,
                "wire_format": wire_format,
                "limit": limit,
                "page_token": page_token,
            },
        )
        return PaginatedDatastreams.model_validate(response.json())


class AsyncDatastreamsResource(AsyncResource):
    """Query all datastreams with optional filters.

    Use this when you want to filter datastreams across exchanges and
    instruments in one call. For a single exchange + instrument, prefer
    :meth:`AsyncExchangesResource.list_datastreams`.

    Pagination limits: ``max=1000, default=100``.

    Example:
        >>> page = await client.datastreams.list(
        ...     exchange="binance", stream_type="trades"
        ... )
        >>> for ds in page.items:
        ...     print(ds.datastream_id, ds.instrument)
    """

    def __init__(self, client: AsyncHTTPClient) -> None:
        super().__init__(client)

    async def list(
        self,
        *,
        exchange: str | None = None,
        instrument: str | None = None,
        stream_type: str | None = None,
        wire_format: str | None = None,
        limit: int = 100,
        page_token: str | None = None,
    ) -> PaginatedDatastreams:
        """List datastreams with optional filters.

        Args:
            limit: Max 1000, default 100.
        """
        response = await self._client.get(
            "/datastreams",
            params={
                "exchange": exchange,
                "instrument": instrument,
                "stream_type": stream_type,
                "wire_format": wire_format,
                "limit": limit,
                "page_token": page_token,
            },
        )
        return PaginatedDatastreams.model_validate(response.json())
