"""Export schemas resource."""

from __future__ import annotations

import builtins
from typing import TYPE_CHECKING, Any

from ticksupply._base import build_idempotency_header
from ticksupply._schema_encoding import Columns, DeriveMap, UnfoldMap, build_content_payload
from ticksupply.models.schema import (
    ExportSchemaListItem,
    ExportSchemaWithVersion,
    StreamCategory,
)
from ticksupply.resources.base import AsyncResource, SyncResource

if TYPE_CHECKING:
    from ticksupply._base import AsyncHTTPClient, SyncHTTPClient


class ExportSchemasResource(SyncResource):
    """Manage custom column schemas used by CSV exports.

    A schema has an immutable identity (``id``, ``name``,
    ``stream_category``) and a sequence of published versions. Change
    content either atomically via :meth:`update` or through the draft
    workflow (:meth:`create_draft` → :meth:`update_draft` →
    :meth:`publish_draft`). Built-in schemas (``is_built_in=True``)
    cannot be modified or deleted.

    Exports snapshot the schema at creation time; publishing a new
    version does not affect existing exports.

    Every mutating method accepts an optional ``idempotency_key`` (UUID
    string) that the server uses to dedupe retries.

    Example:
        >>> schema = client.export_schemas.create(
        ...     name="my_trades",
        ...     stream_category="trade",
        ...     columns=[
        ...         {"output_column": "ts",
        ...          "meta": {"value": "collection_timestamp_ns", "format": "ns"}},
        ...         {"output_column": "price",
        ...          "data": {"binance": {"json": {"path": "data.p",
        ...                                         "type": "decimal(18)"}}}},
        ...     ],
        ... )
        >>> # Iterate on a draft without affecting the published version
        >>> client.export_schemas.create_draft(schema.id)
        >>> client.export_schemas.update_draft(schema.id, columns=[...])
        >>> client.export_schemas.publish_draft(schema.id)
    """

    def __init__(self, client: SyncHTTPClient) -> None:
        super().__init__(client)

    def list(self) -> builtins.list[ExportSchemaListItem]:
        """List all schemas (built-in + user-owned) visible to the account."""
        response = self._client.get("/export-schemas")
        return [ExportSchemaListItem.model_validate(item) for item in response.json()]

    def create(
        self,
        name: str,
        stream_category: StreamCategory | str,
        columns: Columns,
        *,
        unfold: UnfoldMap | None = None,
        derive: DeriveMap | None = None,
        idempotency_key: str | None = None,
    ) -> ExportSchemaWithVersion:
        """Create a custom export schema at version 1.

        Args:
            name: Unique per ``(account, stream_category)``. Conflicts
                with built-in names are rejected.
            columns: At least one; may be model instances or plain dicts.
        """
        payload: dict[str, Any] = {
            "name": name,
            "stream_category": (
                stream_category.value
                if isinstance(stream_category, StreamCategory)
                else stream_category
            ),
            **build_content_payload(columns, unfold, derive),
        }
        response = self._client.post(
            "/export-schemas",
            json_data=payload,
            headers=build_idempotency_header(idempotency_key),
        )
        return ExportSchemaWithVersion.model_validate(response.json())

    def get(self, schema_id: str) -> ExportSchemaWithVersion:
        """Get a schema with its latest published version's content."""
        response = self._client.get(f"/export-schemas/{schema_id}")
        return ExportSchemaWithVersion.model_validate(response.json())

    def update(
        self,
        schema_id: str,
        columns: Columns,
        *,
        unfold: UnfoldMap | None = None,
        derive: DeriveMap | None = None,
    ) -> ExportSchemaWithVersion:
        """Atomically replace a schema's content with a new published version.

        Increments ``version`` by 1 and discards any draft.
        """
        payload = build_content_payload(columns, unfold, derive)
        response = self._client.put(f"/export-schemas/{schema_id}", json_data=payload)
        return ExportSchemaWithVersion.model_validate(response.json())

    def delete(self, schema_id: str, *, idempotency_key: str | None = None) -> None:
        """Delete a user-owned schema."""
        self._client.delete(
            f"/export-schemas/{schema_id}",
            headers=build_idempotency_header(idempotency_key),
        )

    def create_draft(
        self,
        schema_id: str,
        *,
        columns: Columns | None = None,
        unfold: UnfoldMap | None = None,
        derive: DeriveMap | None = None,
        idempotency_key: str | None = None,
    ) -> ExportSchemaWithVersion:
        """Create or replace the draft for a custom schema.

        If ``columns`` is omitted, the server copies the latest published
        version into a new draft (``unfold``/``derive`` are ignored in
        that mode). Otherwise the draft is created directly with the
        supplied content. Replaces any existing draft.
        """
        json_data: dict[str, Any] | None
        if columns is None:
            json_data = None
        else:
            json_data = build_content_payload(columns, unfold, derive)
        response = self._client.post(
            f"/export-schemas/{schema_id}/draft",
            json_data=json_data,
            headers=build_idempotency_header(idempotency_key),
        )
        return ExportSchemaWithVersion.model_validate(response.json())

    def get_draft(self, schema_id: str) -> ExportSchemaWithVersion:
        """Get the current draft for a custom schema."""
        response = self._client.get(f"/export-schemas/{schema_id}/draft")
        return ExportSchemaWithVersion.model_validate(response.json())

    def update_draft(
        self,
        schema_id: str,
        columns: Columns,
        *,
        unfold: UnfoldMap | None = None,
        derive: DeriveMap | None = None,
    ) -> ExportSchemaWithVersion:
        """Replace the contents of an existing draft.

        Raises:
            NotFoundError: If no draft exists (call :meth:`create_draft` first).
        """
        payload = build_content_payload(columns, unfold, derive)
        response = self._client.put(f"/export-schemas/{schema_id}/draft", json_data=payload)
        return ExportSchemaWithVersion.model_validate(response.json())

    def discard_draft(self, schema_id: str, *, idempotency_key: str | None = None) -> None:
        """Delete the draft for a custom schema without publishing it."""
        self._client.delete(
            f"/export-schemas/{schema_id}/draft",
            headers=build_idempotency_header(idempotency_key),
        )

    def publish_draft(
        self, schema_id: str, *, idempotency_key: str | None = None
    ) -> ExportSchemaWithVersion:
        """Promote the current draft to the next published version.

        Raises:
            NotFoundError: If no draft exists.
        """
        response = self._client.post(
            f"/export-schemas/{schema_id}/publish",
            headers=build_idempotency_header(idempotency_key),
        )
        return ExportSchemaWithVersion.model_validate(response.json())


class AsyncExportSchemasResource(AsyncResource):
    """Manage custom column schemas used by CSV exports.

    A schema has an immutable identity (``id``, ``name``,
    ``stream_category``) and a sequence of published versions. Change
    content either atomically via :meth:`update` or through the draft
    workflow (:meth:`create_draft` → :meth:`update_draft` →
    :meth:`publish_draft`). Built-in schemas (``is_built_in=True``)
    cannot be modified or deleted.

    Exports snapshot the schema at creation time; publishing a new
    version does not affect existing exports.

    Every mutating method accepts an optional ``idempotency_key`` (UUID
    string) that the server uses to dedupe retries.

    Example:
        >>> schema = await client.export_schemas.create(
        ...     name="my_trades",
        ...     stream_category="trade",
        ...     columns=[
        ...         {"output_column": "ts",
        ...          "meta": {"value": "collection_timestamp_ns", "format": "ns"}},
        ...         {"output_column": "price",
        ...          "data": {"binance": {"json": {"path": "data.p",
        ...                                         "type": "decimal(18)"}}}},
        ...     ],
        ... )
        >>> # Iterate on a draft without affecting the published version
        >>> await client.export_schemas.create_draft(schema.id)
        >>> await client.export_schemas.update_draft(schema.id, columns=[...])
        >>> await client.export_schemas.publish_draft(schema.id)
    """

    def __init__(self, client: AsyncHTTPClient) -> None:
        super().__init__(client)

    async def list(self) -> builtins.list[ExportSchemaListItem]:
        """List all schemas (built-in + user-owned) visible to the account."""
        response = await self._client.get("/export-schemas")
        return [ExportSchemaListItem.model_validate(item) for item in response.json()]

    async def create(
        self,
        name: str,
        stream_category: StreamCategory | str,
        columns: Columns,
        *,
        unfold: UnfoldMap | None = None,
        derive: DeriveMap | None = None,
        idempotency_key: str | None = None,
    ) -> ExportSchemaWithVersion:
        """Create a custom export schema at version 1.

        Args:
            name: Unique per ``(account, stream_category)``. Conflicts
                with built-in names are rejected.
            columns: At least one; may be model instances or plain dicts.
        """
        payload: dict[str, Any] = {
            "name": name,
            "stream_category": (
                stream_category.value
                if isinstance(stream_category, StreamCategory)
                else stream_category
            ),
            **build_content_payload(columns, unfold, derive),
        }
        response = await self._client.post(
            "/export-schemas",
            json_data=payload,
            headers=build_idempotency_header(idempotency_key),
        )
        return ExportSchemaWithVersion.model_validate(response.json())

    async def get(self, schema_id: str) -> ExportSchemaWithVersion:
        """Get a schema with its latest published version's content."""
        response = await self._client.get(f"/export-schemas/{schema_id}")
        return ExportSchemaWithVersion.model_validate(response.json())

    async def update(
        self,
        schema_id: str,
        columns: Columns,
        *,
        unfold: UnfoldMap | None = None,
        derive: DeriveMap | None = None,
    ) -> ExportSchemaWithVersion:
        """Atomically replace a schema's content with a new published version.

        Increments ``version`` by 1 and discards any draft.
        """
        payload = build_content_payload(columns, unfold, derive)
        response = await self._client.put(f"/export-schemas/{schema_id}", json_data=payload)
        return ExportSchemaWithVersion.model_validate(response.json())

    async def delete(self, schema_id: str, *, idempotency_key: str | None = None) -> None:
        """Delete a user-owned schema."""
        await self._client.delete(
            f"/export-schemas/{schema_id}",
            headers=build_idempotency_header(idempotency_key),
        )

    async def create_draft(
        self,
        schema_id: str,
        *,
        columns: Columns | None = None,
        unfold: UnfoldMap | None = None,
        derive: DeriveMap | None = None,
        idempotency_key: str | None = None,
    ) -> ExportSchemaWithVersion:
        """Create or replace the draft for a custom schema.

        If ``columns`` is omitted, the server copies the latest published
        version into a new draft (``unfold``/``derive`` are ignored in
        that mode). Otherwise the draft is created directly with the
        supplied content. Replaces any existing draft.
        """
        json_data: dict[str, Any] | None
        if columns is None:
            json_data = None
        else:
            json_data = build_content_payload(columns, unfold, derive)
        response = await self._client.post(
            f"/export-schemas/{schema_id}/draft",
            json_data=json_data,
            headers=build_idempotency_header(idempotency_key),
        )
        return ExportSchemaWithVersion.model_validate(response.json())

    async def get_draft(self, schema_id: str) -> ExportSchemaWithVersion:
        """Get the current draft for a custom schema."""
        response = await self._client.get(f"/export-schemas/{schema_id}/draft")
        return ExportSchemaWithVersion.model_validate(response.json())

    async def update_draft(
        self,
        schema_id: str,
        columns: Columns,
        *,
        unfold: UnfoldMap | None = None,
        derive: DeriveMap | None = None,
    ) -> ExportSchemaWithVersion:
        """Replace the contents of an existing draft.

        Raises:
            NotFoundError: If no draft exists (call :meth:`create_draft` first).
        """
        payload = build_content_payload(columns, unfold, derive)
        response = await self._client.put(f"/export-schemas/{schema_id}/draft", json_data=payload)
        return ExportSchemaWithVersion.model_validate(response.json())

    async def discard_draft(self, schema_id: str, *, idempotency_key: str | None = None) -> None:
        """Delete the draft for a custom schema without publishing it."""
        await self._client.delete(
            f"/export-schemas/{schema_id}/draft",
            headers=build_idempotency_header(idempotency_key),
        )

    async def publish_draft(
        self, schema_id: str, *, idempotency_key: str | None = None
    ) -> ExportSchemaWithVersion:
        """Promote the current draft to the next published version.

        Raises:
            NotFoundError: If no draft exists.
        """
        response = await self._client.post(
            f"/export-schemas/{schema_id}/publish",
            headers=build_idempotency_header(idempotency_key),
        )
        return ExportSchemaWithVersion.model_validate(response.json())
