"""Subscriptions resource for managing data stream subscriptions."""

from __future__ import annotations

import builtins
from collections.abc import AsyncIterator, Iterator
from typing import TYPE_CHECKING

from ticksupply._base import build_idempotency_header
from ticksupply.models.subscription import (
    PaginatedSubscriptions,
    Subscription,
    SubscriptionResponse,
    SubscriptionSpan,
)
from ticksupply.resources.base import AsyncResource, SyncResource

if TYPE_CHECKING:
    from ticksupply._base import AsyncHTTPClient, SyncHTTPClient


class SubscriptionsResource(SyncResource):
    """Create and manage data stream subscriptions.

    A subscription begins collection immediately and keeps running until
    paused or deleted. Pause/resume are idempotent. Every mutating
    method accepts an optional ``idempotency_key`` (UUID string) that
    the server uses to dedupe retries.

    Pagination limits: ``max=100, default=50``.

    Example:
        >>> sub = client.subscriptions.create(datastream_id=123)
        >>> client.subscriptions.pause(sub.id)
        >>> client.subscriptions.resume(sub.id)
        >>> for s in client.subscriptions.list_all():
        ...     print(s.id, s.status)
        >>> client.subscriptions.delete(sub.id)
    """

    def __init__(self, client: SyncHTTPClient) -> None:
        super().__init__(client)

    def list(
        self,
        *,
        limit: int | None = None,
        page_token: str | None = None,
    ) -> PaginatedSubscriptions:
        """List subscriptions for the authenticated account."""
        response = self._client.get(
            "/subscriptions",
            params={"limit": limit, "page_token": page_token},
        )
        return PaginatedSubscriptions.model_validate(response.json())

    def list_all(self, *, limit: int | None = None) -> Iterator[Subscription]:
        """Iterate over all subscriptions, paging automatically."""
        page_token: str | None = None
        while True:
            page = self.list(limit=limit, page_token=page_token)
            yield from page.items
            if not page.has_next:
                break
            page_token = page.next_page_token

    def get(self, subscription_id: str) -> Subscription:
        """Get a subscription by ID."""
        response = self._client.get(f"/subscriptions/{subscription_id}")
        return Subscription.model_validate(response.json())

    def create(
        self,
        datastream_id: int,
        *,
        idempotency_key: str | None = None,
    ) -> SubscriptionResponse:
        """Create a new subscription. Collection starts immediately.

        The returned ``spans`` list is always empty on create — call
        :meth:`list_spans` to retrieve the initial active span.
        """
        response = self._client.post(
            "/subscriptions",
            json_data={"datastream_id": datastream_id},
            headers=build_idempotency_header(idempotency_key),
        )
        return SubscriptionResponse.model_validate(response.json())

    def delete(self, subscription_id: str, *, idempotency_key: str | None = None) -> None:
        """Delete a subscription.

        Collection stops immediately. Existing export artifacts remain
        downloadable, but **new exports for this datastream are rejected
        with 403 until you re-subscribe** — re-subscribing starts a fresh
        span, it does not restore the deleted subscription's history.
        """
        self._client.delete(
            f"/subscriptions/{subscription_id}",
            headers=build_idempotency_header(idempotency_key),
        )

    def pause(self, subscription_id: str, *, idempotency_key: str | None = None) -> None:
        """Pause collection. Idempotent; no-op if already paused."""
        self._client.post(
            f"/subscriptions/{subscription_id}/pause",
            headers=build_idempotency_header(idempotency_key),
        )

    def resume(self, subscription_id: str, *, idempotency_key: str | None = None) -> None:
        """Resume collection for a paused subscription.

        Idempotent; no-op if already active. Cannot resume a deleted
        subscription (create a new one instead).
        """
        self._client.post(
            f"/subscriptions/{subscription_id}/resume",
            headers=build_idempotency_header(idempotency_key),
        )

    def list_spans(self, subscription_id: str) -> builtins.list[SubscriptionSpan]:
        """List collection spans for a subscription.

        Spans are the time ranges over which the subscription was active;
        only data from these ranges is available for export.
        """
        response = self._client.get(f"/subscriptions/{subscription_id}/spans")
        return [SubscriptionSpan.model_validate(item) for item in response.json()]


class AsyncSubscriptionsResource(AsyncResource):
    """Create and manage data stream subscriptions.

    A subscription begins collection immediately and keeps running until
    paused or deleted. Pause/resume are idempotent. Every mutating
    method accepts an optional ``idempotency_key`` (UUID string) that
    the server uses to dedupe retries.

    Pagination limits: ``max=100, default=50``.

    Example:
        >>> sub = await client.subscriptions.create(datastream_id=123)
        >>> await client.subscriptions.pause(sub.id)
        >>> await client.subscriptions.resume(sub.id)
        >>> async for s in client.subscriptions.list_all():
        ...     print(s.id, s.status)
        >>> await client.subscriptions.delete(sub.id)
    """

    def __init__(self, client: AsyncHTTPClient) -> None:
        super().__init__(client)

    async def list(
        self,
        *,
        limit: int | None = None,
        page_token: str | None = None,
    ) -> PaginatedSubscriptions:
        """List subscriptions for the authenticated account."""
        response = await self._client.get(
            "/subscriptions",
            params={"limit": limit, "page_token": page_token},
        )
        return PaginatedSubscriptions.model_validate(response.json())

    async def list_all(self, *, limit: int | None = None) -> AsyncIterator[Subscription]:
        """Iterate over all subscriptions, paging automatically."""
        page_token: str | None = None
        while True:
            page = await self.list(limit=limit, page_token=page_token)
            for item in page.items:
                yield item
            if not page.has_next:
                break
            page_token = page.next_page_token

    async def get(self, subscription_id: str) -> Subscription:
        """Get a subscription by ID."""
        response = await self._client.get(f"/subscriptions/{subscription_id}")
        return Subscription.model_validate(response.json())

    async def create(
        self,
        datastream_id: int,
        *,
        idempotency_key: str | None = None,
    ) -> SubscriptionResponse:
        """Create a new subscription. Collection starts immediately.

        The returned ``spans`` list is always empty on create — call
        :meth:`list_spans` to retrieve the initial active span.
        """
        response = await self._client.post(
            "/subscriptions",
            json_data={"datastream_id": datastream_id},
            headers=build_idempotency_header(idempotency_key),
        )
        return SubscriptionResponse.model_validate(response.json())

    async def delete(self, subscription_id: str, *, idempotency_key: str | None = None) -> None:
        """Delete a subscription.

        Collection stops immediately. Existing export artifacts remain
        downloadable, but **new exports for this datastream are rejected
        with 403 until you re-subscribe** — re-subscribing starts a fresh
        span, it does not restore the deleted subscription's history.
        """
        await self._client.delete(
            f"/subscriptions/{subscription_id}",
            headers=build_idempotency_header(idempotency_key),
        )

    async def pause(self, subscription_id: str, *, idempotency_key: str | None = None) -> None:
        """Pause collection. Idempotent; no-op if already paused."""
        await self._client.post(
            f"/subscriptions/{subscription_id}/pause",
            headers=build_idempotency_header(idempotency_key),
        )

    async def resume(self, subscription_id: str, *, idempotency_key: str | None = None) -> None:
        """Resume collection for a paused subscription.

        Idempotent; no-op if already active. Cannot resume a deleted
        subscription (create a new one instead).
        """
        await self._client.post(
            f"/subscriptions/{subscription_id}/resume",
            headers=build_idempotency_header(idempotency_key),
        )

    async def list_spans(self, subscription_id: str) -> builtins.list[SubscriptionSpan]:
        """List collection spans for a subscription.

        Spans are the time ranges over which the subscription was active;
        only data from these ranges is available for export.
        """
        response = await self._client.get(f"/subscriptions/{subscription_id}/spans")
        return [SubscriptionSpan.model_validate(item) for item in response.json()]
