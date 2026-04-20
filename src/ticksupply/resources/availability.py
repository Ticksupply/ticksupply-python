"""Availability resource for data availability queries."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ticksupply.models.export import AvailabilityResponse
from ticksupply.resources.base import AsyncResource, SyncResource

if TYPE_CHECKING:
    from ticksupply._base import AsyncHTTPClient, SyncHTTPClient


class AvailabilityResource(SyncResource):
    """Query what historical data has been collected for a datastream.

    Availability is reported as a list of time ranges (nanoseconds since
    epoch) with row estimates. Use this to size exports or to check
    whether a range is covered before creating an export job.

    Example:
        >>> info = client.availability.get(datastream_id=123)
        >>> for r in info.ranges:
        ...     print(r.from_ns, r.to_ns, r.rows_estimate)
    """

    def __init__(self, client: SyncHTTPClient) -> None:
        super().__init__(client)

    def get(self, datastream_id: int) -> AvailabilityResponse:
        """Get data availability for a datastream."""
        response = self._client.get(
            "/availability",
            params={"datastream_id": datastream_id},
        )
        return AvailabilityResponse.model_validate(response.json())


class AsyncAvailabilityResource(AsyncResource):
    """Query what historical data has been collected for a datastream.

    Availability is reported as a list of time ranges (nanoseconds since
    epoch) with row estimates. Use this to size exports or to check
    whether a range is covered before creating an export job.

    Example:
        >>> info = await client.availability.get(datastream_id=123)
        >>> for r in info.ranges:
        ...     print(r.from_ns, r.to_ns, r.rows_estimate)
    """

    def __init__(self, client: AsyncHTTPClient) -> None:
        super().__init__(client)

    async def get(self, datastream_id: int) -> AvailabilityResponse:
        """Get data availability for a datastream."""
        response = await self._client.get(
            "/availability",
            params={"datastream_id": datastream_id},
        )
        return AvailabilityResponse.model_validate(response.json())
