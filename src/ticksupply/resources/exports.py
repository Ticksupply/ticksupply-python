"""Exports resource for data export operations."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ticksupply._base import build_idempotency_header, encode_timestamp
from ticksupply._schema_encoding import encode_inline_schema
from ticksupply.models.export import (
    ExportDownloadResponse,
    ExportJob,
    PaginatedExportJobs,
)
from ticksupply.resources.base import AsyncResource, SyncResource

if TYPE_CHECKING:
    from ticksupply._base import AsyncHTTPClient, SyncHTTPClient


# A timestamp accepted by the API: datetime (UTC-normalized), int nanoseconds,
# or a raw string (ISO 8601 or nanoseconds as string).
Timestamp = datetime | int | str

# Schema reference: a string (``"raw"``, built-in name, or schema ID) or an
# inline object with ``columns`` (and optional ``unfold`` / ``derive``).
SchemaRef = str | dict[str, Any]


class ExportsResource(SyncResource):
    """Create and download historical-data exports.

    An export is created against an existing subscription's collection
    spans and runs asynchronously; poll :meth:`get` until ``status`` is
    ``succeeded``, then call :meth:`get_download` for presigned URLs
    (valid 5 minutes).

    Every mutating method accepts an optional ``idempotency_key`` (UUID
    string) that the server uses to dedupe retries.

    Pagination limits on :meth:`list`: ``max=100, default=50``.

    Example:
        >>> from datetime import datetime, timedelta, timezone
        >>> end = datetime.now(timezone.utc)
        >>> start = end - timedelta(hours=24)
        >>> job = client.exports.create(
        ...     datastream_id=123, start_time=start, end_time=end,
        ...     schema="normalized",
        ... )
        >>> # poll job.status == "succeeded" in practice
        >>> download = client.exports.get_download(job.id)
        >>> for artifact in download.artifacts:
        ...     print(artifact.filename, artifact.url)
    """

    def __init__(self, client: SyncHTTPClient) -> None:
        super().__init__(client)

    def list(
        self,
        *,
        limit: int | None = None,
        page_token: str | None = None,
    ) -> PaginatedExportJobs:
        """List export jobs for the authenticated account."""
        response = self._client.get(
            "/exports",
            params={"limit": limit, "page_token": page_token},
        )
        return PaginatedExportJobs.model_validate(response.json())

    def list_all(self, *, limit: int | None = None) -> Iterator[ExportJob]:
        """Iterate over all export jobs, paging automatically."""
        page_token: str | None = None
        while True:
            page = self.list(limit=limit, page_token=page_token)
            yield from page.items
            if not page.has_next:
                break
            page_token = page.next_page_token

    def get(self, export_id: str) -> ExportJob:
        """Get an export job by ID."""
        response = self._client.get(f"/exports/{export_id}")
        return ExportJob.model_validate(response.json())

    def create(
        self,
        datastream_id: int,
        start_time: Timestamp,
        end_time: Timestamp,
        *,
        schema: SchemaRef | None = None,
        idempotency_key: str | None = None,
    ) -> ExportJob:
        """Create a new export job.

        The caller must already have an active or paused subscription to
        ``datastream_id``; the export only covers periods when the
        subscription was active.

        Args:
            start_time: Range start. Accepts ``datetime`` (UTC if naive),
                ``int`` nanoseconds since epoch, or ``str`` (ISO 8601 or
                nanoseconds as a string).
            end_time: Range end. Same accepted types as ``start_time``.
            schema: Column schema. ``"raw"`` (default), a built-in name
                (e.g. ``"normalized"``), a schema ID (``"sch_..."``), or
                an inline dict with ``columns`` (and optional ``unfold`` /
                ``derive``). Items inside an inline dict may be model
                instances or plain dicts.
        """
        payload: dict[str, Any] = {
            "datastream_id": datastream_id,
            "start_time": encode_timestamp(start_time),
            "end_time": encode_timestamp(end_time),
        }
        normalized_schema = encode_inline_schema(schema)
        if normalized_schema is not None:
            payload["schema"] = normalized_schema

        response = self._client.post(
            "/exports",
            json_data=payload,
            headers=build_idempotency_header(idempotency_key),
        )
        return ExportJob.model_validate(response.json())

    def get_download(self, export_id: str) -> ExportDownloadResponse:
        """Get presigned download URLs for a completed export.

        Requires ``status == "succeeded"``. URLs are valid for 5 minutes.
        Large exports may be split into multiple artifacts.
        """
        response = self._client.get(f"/exports/{export_id}/download")
        return ExportDownloadResponse.model_validate(response.json())

    def delete(self, export_id: str, *, idempotency_key: str | None = None) -> None:
        """Delete an export job. Idempotent."""
        self._client.delete(
            f"/exports/{export_id}",
            headers=build_idempotency_header(idempotency_key),
        )

    def cancel(self, export_id: str, *, idempotency_key: str | None = None) -> None:
        """Cancel a queued or running export. Idempotent."""
        self._client.post(
            f"/exports/{export_id}/cancel",
            headers=build_idempotency_header(idempotency_key),
        )


class AsyncExportsResource(AsyncResource):
    """Create and download historical-data exports.

    An export is created against an existing subscription's collection
    spans and runs asynchronously; poll :meth:`get` until ``status`` is
    ``succeeded``, then call :meth:`get_download` for presigned URLs
    (valid 5 minutes).

    Every mutating method accepts an optional ``idempotency_key`` (UUID
    string) that the server uses to dedupe retries.

    Pagination limits on :meth:`list`: ``max=100, default=50``.

    Example:
        >>> from datetime import datetime, timedelta, timezone
        >>> end = datetime.now(timezone.utc)
        >>> start = end - timedelta(hours=24)
        >>> job = await client.exports.create(
        ...     datastream_id=123, start_time=start, end_time=end,
        ...     schema="normalized",
        ... )
        >>> # poll job.status == "succeeded" in practice
        >>> download = await client.exports.get_download(job.id)
        >>> for artifact in download.artifacts:
        ...     print(artifact.filename, artifact.url)
    """

    def __init__(self, client: AsyncHTTPClient) -> None:
        super().__init__(client)

    async def list(
        self,
        *,
        limit: int | None = None,
        page_token: str | None = None,
    ) -> PaginatedExportJobs:
        """List export jobs for the authenticated account."""
        response = await self._client.get(
            "/exports",
            params={"limit": limit, "page_token": page_token},
        )
        return PaginatedExportJobs.model_validate(response.json())

    async def list_all(self, *, limit: int | None = None) -> AsyncIterator[ExportJob]:
        """Iterate over all export jobs, paging automatically."""
        page_token: str | None = None
        while True:
            page = await self.list(limit=limit, page_token=page_token)
            for item in page.items:
                yield item
            if not page.has_next:
                break
            page_token = page.next_page_token

    async def get(self, export_id: str) -> ExportJob:
        """Get an export job by ID."""
        response = await self._client.get(f"/exports/{export_id}")
        return ExportJob.model_validate(response.json())

    async def create(
        self,
        datastream_id: int,
        start_time: Timestamp,
        end_time: Timestamp,
        *,
        schema: SchemaRef | None = None,
        idempotency_key: str | None = None,
    ) -> ExportJob:
        """Create a new export job.

        The caller must already have an active or paused subscription to
        ``datastream_id``; the export only covers periods when the
        subscription was active.

        Args:
            start_time: Range start. Accepts ``datetime`` (UTC if naive),
                ``int`` nanoseconds since epoch, or ``str`` (ISO 8601 or
                nanoseconds as a string).
            end_time: Range end. Same accepted types as ``start_time``.
            schema: Column schema. ``"raw"`` (default), a built-in name
                (e.g. ``"normalized"``), a schema ID (``"sch_..."``), or
                an inline dict with ``columns`` (and optional ``unfold`` /
                ``derive``). Items inside an inline dict may be model
                instances or plain dicts.
        """
        payload: dict[str, Any] = {
            "datastream_id": datastream_id,
            "start_time": encode_timestamp(start_time),
            "end_time": encode_timestamp(end_time),
        }
        normalized_schema = encode_inline_schema(schema)
        if normalized_schema is not None:
            payload["schema"] = normalized_schema

        response = await self._client.post(
            "/exports",
            json_data=payload,
            headers=build_idempotency_header(idempotency_key),
        )
        return ExportJob.model_validate(response.json())

    async def get_download(self, export_id: str) -> ExportDownloadResponse:
        """Get presigned download URLs for a completed export.

        Requires ``status == "succeeded"``. URLs are valid for 5 minutes.
        Large exports may be split into multiple artifacts.
        """
        response = await self._client.get(f"/exports/{export_id}/download")
        return ExportDownloadResponse.model_validate(response.json())

    async def delete(self, export_id: str, *, idempotency_key: str | None = None) -> None:
        """Delete an export job. Idempotent."""
        await self._client.delete(
            f"/exports/{export_id}",
            headers=build_idempotency_header(idempotency_key),
        )

    async def cancel(self, export_id: str, *, idempotency_key: str | None = None) -> None:
        """Cancel a queued or running export. Idempotent."""
        await self._client.post(
            f"/exports/{export_id}/cancel",
            headers=build_idempotency_header(idempotency_key),
        )
