"""Schema payload serialization helpers.

Schema content — ``columns`` with optional ``unfold`` / ``derive`` — appears
in two places: the export-schemas CRUD endpoints and inline on
``exports.create``. Both accept either Pydantic model instances or plain
dicts; this module normalizes either form into JSON-safe dicts.
"""

from __future__ import annotations

from typing import Any

from ticksupply.models.schema import CreateSchemaColumnRequest, DeriveField, UnfoldConfig

Columns = list[CreateSchemaColumnRequest] | list[dict[str, Any]]
UnfoldMap = dict[str, UnfoldConfig] | dict[str, dict[str, Any]]
DeriveMap = dict[str, list[DeriveField]] | dict[str, list[dict[str, Any]]]


def dump_columns(columns: Columns) -> list[dict[str, Any]]:
    """Normalize a columns list of model instances or dicts into plain dicts."""
    result: list[dict[str, Any]] = []
    for col in columns:
        if isinstance(col, CreateSchemaColumnRequest):
            result.append(col.model_dump(by_alias=True, exclude_none=True))
        else:
            result.append(col)
    return result


def dump_unfold(unfold: UnfoldMap | None) -> dict[str, dict[str, Any]] | None:
    """Normalize an unfold map of model instances or dicts into plain dicts."""
    if unfold is None:
        return None
    result: dict[str, dict[str, Any]] = {}
    for exchange, config in unfold.items():
        if isinstance(config, UnfoldConfig):
            result[exchange] = config.model_dump(by_alias=True, exclude_none=True)
        else:
            result[exchange] = config
    return result


def dump_derive(derive: DeriveMap | None) -> dict[str, list[dict[str, Any]]] | None:
    """Normalize a derive map of model instances or dicts into plain dicts."""
    if derive is None:
        return None
    result: dict[str, list[dict[str, Any]]] = {}
    for exchange, fields in derive.items():
        result[exchange] = [
            f.model_dump(by_alias=True, exclude_none=True) if isinstance(f, DeriveField) else f
            for f in fields
        ]
    return result


def build_content_payload(
    columns: Columns,
    unfold: UnfoldMap | None,
    derive: DeriveMap | None,
) -> dict[str, Any]:
    """Build a schema-content payload with columns and optional unfold/derive."""
    payload: dict[str, Any] = {"columns": dump_columns(columns)}
    dumped_unfold = dump_unfold(unfold)
    if dumped_unfold is not None:
        payload["unfold"] = dumped_unfold
    dumped_derive = dump_derive(derive)
    if dumped_derive is not None:
        payload["derive"] = dumped_derive
    return payload


def encode_inline_schema(schema: str | dict[str, Any] | None) -> str | dict[str, Any] | None:
    """Normalize an inline schema spec for ``exports.create`` into a JSON-safe form.

    String refs (``"raw"``, a built-in name, or a schema ID) and ``None`` pass
    through. For a dict, ``columns``/``unfold``/``derive`` are dumped if
    present, and unrecognized keys are preserved for forward compatibility.
    """
    if schema is None or isinstance(schema, str):
        return schema
    result: dict[str, Any] = {}
    columns = schema.get("columns")
    if columns is not None:
        result["columns"] = dump_columns(columns)
    unfold = schema.get("unfold")
    if unfold is not None:
        result["unfold"] = dump_unfold(unfold)
    derive = schema.get("derive")
    if derive is not None:
        result["derive"] = dump_derive(derive)
    for k, v in schema.items():
        if k not in result:
            result[k] = v
    return result
