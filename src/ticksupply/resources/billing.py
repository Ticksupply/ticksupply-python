"""Billing resource for plan and usage summary."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ticksupply.models.billing import BillingSummary
from ticksupply.resources.base import AsyncResource, SyncResource

if TYPE_CHECKING:
    from ticksupply._base import AsyncHTTPClient, SyncHTTPClient


class BillingResource(SyncResource):
    """Inspect account billing state and current-period usage.

    Useful for surfacing plan info in your own UI or for diagnosing a
    ``402 payment_required`` response programmatically.

    Example:
        >>> summary = client.billing.get_summary()
        >>> print(summary.access_status.value, summary.plan_code)
        >>> print(summary.usage.export_gb_total_decimal, "GiB exported")
    """

    def __init__(self, client: SyncHTTPClient) -> None:
        super().__init__(client)

    def get_summary(self) -> BillingSummary:
        """Get billing summary for the authenticated account."""
        response = self._client.get("/billing/summary")
        return BillingSummary.model_validate(response.json())


class AsyncBillingResource(AsyncResource):
    """Inspect account billing state and current-period usage.

    Useful for surfacing plan info in your own UI or for diagnosing a
    ``402 payment_required`` response programmatically.

    Example:
        >>> summary = await client.billing.get_summary()
        >>> print(summary.access_status.value, summary.plan_code)
        >>> print(summary.usage.export_gb_total_decimal, "GiB exported")
    """

    def __init__(self, client: AsyncHTTPClient) -> None:
        super().__init__(client)

    async def get_summary(self) -> BillingSummary:
        """Get billing summary for the authenticated account."""
        response = await self._client.get("/billing/summary")
        return BillingSummary.model_validate(response.json())
