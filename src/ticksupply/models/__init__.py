"""Ticksupply API data models.

This module exports all Pydantic models used by the Ticksupply client.
"""

from __future__ import annotations

from ticksupply.models.billing import AccessStatus, BillingSummary, BillingUsage
from ticksupply.models.catalog import (
    DatastreamInfo,
    Exchange,
    Instrument,
    PaginatedDatastreams,
    PaginatedInstruments,
)
from ticksupply.models.common import ErrorDetail, ErrorResponse
from ticksupply.models.export import (
    ArtifactDownload,
    AvailabilityRange,
    AvailabilityResponse,
    ExportDownloadResponse,
    ExportJob,
    ExportStatus,
    PaginatedExportJobs,
)
from ticksupply.models.schema import (
    CreateSchemaColumnRequest,
    DeriveArrayInput,
    DeriveField,
    ExchangeExtractor,
    ExportSchema,
    ExportSchemaListItem,
    ExportSchemaWithVersion,
    JsonExtraction,
    MetaExtraction,
    StreamCategory,
    UnfoldConfig,
)
from ticksupply.models.subscription import (
    PaginatedSubscriptions,
    Subscription,
    SubscriptionResponse,
    SubscriptionSpan,
    SubscriptionStatus,
)

__all__ = [
    # Common
    "ErrorDetail",
    "ErrorResponse",
    # Catalog
    "Exchange",
    "Instrument",
    "PaginatedInstruments",
    "DatastreamInfo",
    "PaginatedDatastreams",
    # Subscription
    "Subscription",
    "SubscriptionResponse",
    "SubscriptionSpan",
    "SubscriptionStatus",
    "PaginatedSubscriptions",
    # Export
    "ExportJob",
    "ExportStatus",
    "PaginatedExportJobs",
    "ExportDownloadResponse",
    "ArtifactDownload",
    "AvailabilityRange",
    "AvailabilityResponse",
    # Export schemas
    "CreateSchemaColumnRequest",
    "DeriveArrayInput",
    "DeriveField",
    "ExchangeExtractor",
    "ExportSchema",
    "ExportSchemaListItem",
    "ExportSchemaWithVersion",
    "JsonExtraction",
    "MetaExtraction",
    "StreamCategory",
    "UnfoldConfig",
    # Billing
    "AccessStatus",
    "BillingSummary",
    "BillingUsage",
]
