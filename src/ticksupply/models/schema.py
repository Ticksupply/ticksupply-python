"""Export schema models.

An *export schema* defines how raw per-message JSON is flattened into the
columns of a CSV export. Schemas are composed of :class:`CreateSchemaColumnRequest`
entries that extract either system metadata (``meta``) or per-exchange JSON
paths (``data``). Optional ``unfold`` rules expand JSON arrays into one row
per element; optional ``derive`` rules synthesize fields before extraction.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import ConfigDict, Field

from ticksupply.models.common import BaseAPIModel


class StreamCategory(str, Enum):
    """Stream category a schema applies to."""

    TRADE = "trade"
    ORDERBOOK = "orderbook"
    BOOK_UPDATE = "book_update"
    QUOTE = "quote"
    KLINE = "kline"
    TICKER = "ticker"
    LIQUIDATION = "liquidation"


class MetaExtraction(BaseAPIModel):
    """Extract a system metadata value (e.g., collection timestamp).

    Attributes:
        value: System metadata value to extract. Currently only
            ``collection_timestamp_ns`` is supported.
        format: Output format for timestamp values. Defaults to ``ns``.
    """

    value: Literal["collection_timestamp_ns"]
    format: Literal["ns", "us", "ms", "s", "iso8601"] = "ns"


class JsonExtraction(BaseAPIModel):
    """Extract a value from the raw JSON message.

    Attributes:
        path: Dot-notation path (e.g., ``"data.p"``).
        type: Data type for extraction. Use ``decimal(N)`` for financial
            values, ``f64`` for percentages, ``i64`` for integers,
            ``string`` for text, ``bool`` for booleans.
    """

    path: str
    type: str


class ExchangeExtractor(BaseAPIModel):
    """Per-exchange extraction rule.

    The ``json`` attribute is exposed as ``json_`` in Python to avoid
    clashing with :meth:`pydantic.BaseModel.json`. Serialization uses
    the JSON key ``"json"``.

    Attributes:
        json_: JSON path extraction for this exchange.
        transform: Optional SQL expression with ``{v}`` placeholder,
            applied after extraction.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    json_: JsonExtraction | None = Field(default=None, alias="json")
    transform: str | None = None


class CreateSchemaColumnRequest(BaseAPIModel):
    """A single column definition in an export schema.

    Exactly one of ``meta`` or ``data`` should be set. ``data`` is a mapping
    from exchange code to :class:`ExchangeExtractor`.

    Attributes:
        output_column: Column name in the exported file.
        meta: System metadata extraction.
        data: Per-exchange extraction map (keys are exchange codes).
    """

    output_column: str
    meta: MetaExtraction | None = None
    data: dict[str, ExchangeExtractor] | None = None


class UnfoldConfig(BaseAPIModel):
    """Per-exchange unfold configuration.

    When an exchange packs multiple events into a JSON array, unfold expands
    each element into its own row.

    Attributes:
        path: Dot-notation path to the JSON array within the raw message.
    """

    path: str


class DeriveArrayInput(BaseAPIModel):
    """One array input for a :class:`DeriveField` with ``tagged_concat``.

    Attributes:
        path: Dot-notation path into the raw message pointing at an array.
        tag: Tag applied to each element coming from this array.
    """

    path: str
    tag: str


class DeriveField(BaseAPIModel):
    """A synthetic field computed from the raw message before extraction.

    Derived fields can be referenced by column paths (``data.{field}.{...}``)
    and targeted by ``unfold.path``. The built-in ``book_update`` /
    ``normalized`` schema uses this to merge ``bids`` and ``asks`` into one
    tagged array.
    """

    field: str
    op: Literal["tagged_concat"]
    arrays: list[DeriveArrayInput]
    tag_field: str
    value_field: str


class ExportSchema(BaseAPIModel):
    """Identity fields shared by every export schema response.

    Attributes:
        id: Prefixed schema ID (e.g., ``sch_xxx``).
        name: Schema name.
        stream_category: Stream category this schema applies to.
        is_built_in: ``True`` for read-only schemas provided by Ticksupply.
        created_at: Creation timestamp.
    """

    id: str
    name: str
    stream_category: StreamCategory
    is_built_in: bool
    created_at: datetime


class ExportSchemaListItem(ExportSchema):
    """Slim schema representation returned by the list endpoint.

    Attributes:
        version: Latest published version number. ``0`` if none published.
        has_draft: Whether an unpublished draft exists.
    """

    version: int
    has_draft: bool


class ExportSchemaWithVersion(ExportSchema):
    """Export schema with the content of its latest published version.

    Returned by create, get, update, publish, and draft endpoints. Exports
    that reference the schema by name or ID snapshot the latest published
    version at the time the export is created.

    Attributes:
        version: Published version number reflected in this response.
        has_draft: Whether an unpublished draft exists.
        columns: Column definitions in output order.
        unfold: Per-exchange unfold rules, if any.
        derive: Per-exchange derived-field rules, if any.
    """

    version: int
    has_draft: bool
    columns: list[CreateSchemaColumnRequest]
    unfold: dict[str, UnfoldConfig] | None = None
    derive: dict[str, list[DeriveField]] | None = None
