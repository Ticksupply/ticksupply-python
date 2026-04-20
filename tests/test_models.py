"""Tests for Pydantic models."""

from decimal import Decimal

from ticksupply.models.billing import AccessStatus, BillingSummary
from ticksupply.models.catalog import (
    DatastreamInfo,
    Exchange,
    Instrument,
    PaginatedInstruments,
)
from ticksupply.models.common import ErrorResponse
from ticksupply.models.export import (
    AvailabilityRange,
    ExportJob,
    ExportStatus,
)
from ticksupply.models.schema import (
    ExportSchemaListItem,
    ExportSchemaWithVersion,
    StreamCategory,
)
from ticksupply.models.subscription import (
    Subscription,
    SubscriptionSpan,
    SubscriptionStatus,
)


class TestCommonModels:
    """Test common models."""

    def test_error_response(self) -> None:
        """ErrorResponse parses code/message and optional details."""
        data = {
            "error": {
                "code": "not_found",
                "message": "Resource not found",
                "details": {"resource": "subscription"},
            }
        }
        response = ErrorResponse.model_validate(data)
        assert response.error.code == "not_found"
        assert response.error.message == "Resource not found"
        assert response.error.details == {"resource": "subscription"}

    def test_error_response_without_details(self) -> None:
        """ErrorResponse works without details (typical live response)."""
        data = {
            "error": {
                "code": "internal",
                "message": "Server error",
            }
        }
        response = ErrorResponse.model_validate(data)
        assert response.error.details is None

    def test_error_response_ignores_unknown_fields(self) -> None:
        """Forward-compatible: unknown fields are silently dropped."""
        data = {
            "error": {
                "code": "not_found",
                "message": "x",
                "legacy_trace_id": "trace-abc",
            }
        }
        # Should not raise
        ErrorResponse.model_validate(data)


class TestCatalogModels:
    """Test catalog models."""

    def test_exchange(self) -> None:
        exchange = Exchange.model_validate({"code": "binance", "display_name": "Binance"})
        assert exchange.code == "binance"

    def test_instrument(self) -> None:
        instrument = Instrument.model_validate(
            {"symbol": "BTCUSDT", "base": "BTC", "quote": "USDT", "instrument_type": "spot"}
        )
        assert instrument.symbol == "BTCUSDT"
        assert instrument.base == "BTC"

    def test_instrument_optional_fields(self) -> None:
        instrument = Instrument.model_validate({"symbol": "BTCUSDT"})
        assert instrument.base is None
        assert instrument.quote is None
        assert instrument.instrument_type is None

    def test_datastream_info(self) -> None:
        ds = DatastreamInfo.model_validate(
            {
                "datastream_id": 100,
                "exchange": "binance",
                "instrument": "BTCUSDT",
                "stream_type": "trades",
                "wire_format": "json",
            }
        )
        assert ds.datastream_id == 100

    def test_paginated_instruments(self) -> None:
        page = PaginatedInstruments.model_validate(
            {
                "items": [
                    {"symbol": "BTCUSDT", "base": "BTC", "quote": "USDT"},
                    {"symbol": "ETHUSDT", "base": "ETH", "quote": "USDT"},
                ],
                "total": 100,
                "limit": 50,
                "next_page_token": "token123",
            }
        )
        assert len(page.items) == 2
        assert page.has_next is True

    def test_paginated_no_next_page(self) -> None:
        page = PaginatedInstruments.model_validate(
            {"items": [], "total": 0, "limit": 50, "next_page_token": None}
        )
        assert page.has_next is False


class TestSubscriptionModels:
    def test_subscription_status_enum(self) -> None:
        assert SubscriptionStatus.ACTIVE == "active"
        assert SubscriptionStatus.PAUSED == "paused"
        assert SubscriptionStatus.DELETED == "deleted"

    def test_subscription_span(self) -> None:
        span = SubscriptionSpan.model_validate(
            {
                "id": "spn_0194a1b2c3d4e5f6a7b8c9d0e1f2a3b4",
                "started_at": "2025-01-01T00:00:00Z",
                "ended_at": "2025-01-02T00:00:00Z",
            }
        )
        assert span.ended_at is not None

    def test_subscription_span_ongoing(self) -> None:
        span = SubscriptionSpan.model_validate(
            {
                "id": "spn_0194a1b2c3d4e5f6a7b8c9d0e1f2a3b4",
                "started_at": "2025-01-01T00:00:00Z",
                "ended_at": None,
            }
        )
        assert span.ended_at is None

    def test_subscription(self) -> None:
        sub = Subscription.model_validate(
            {
                "id": "sub_550e8400e29b41d4a716446655440000",
                "datastream_id": 1001,
                "status": "active",
                "created_at": "2025-01-01T00:00:00Z",
                "datastream": None,
            }
        )
        assert sub.status == SubscriptionStatus.ACTIVE
        assert sub.datastream is None


class TestExportModels:
    def test_export_status_enum(self) -> None:
        assert ExportStatus.QUEUED == "queued"
        assert ExportStatus.SUCCEEDED == "succeeded"
        assert ExportStatus.CANCELED == "canceled"

    def test_export_job(self) -> None:
        job = ExportJob.model_validate(
            {
                "id": "exp_123",
                "datastream_id": 100,
                "start_time": 1704067200000000000,
                "end_time": 1704153600000000000,
                "format": "csv",
                "status": "succeeded",
                "created_at": "2025-01-01T00:00:00Z",
                "finished_at": "2025-01-01T00:05:00Z",
            }
        )
        assert job.status == ExportStatus.SUCCEEDED

    def test_availability_range_from_to_mapping(self) -> None:
        range_ = AvailabilityRange.model_validate(
            {
                "from": 1704067200000000000,
                "to": 1704153600000000000,
                "rows_estimate": 1000000,
            }
        )
        assert range_.from_ns == 1704067200000000000
        assert range_.to_ns == 1704153600000000000


class TestBillingModels:
    def test_billing_summary_active(self) -> None:
        """Parses a representative ACTIVE-plan summary from the live API."""
        data = {
            "access_status": "ACTIVE",
            "plan_code": "starter",
            "current_period_end": "2026-05-12T23:34:19Z",
            "usage": {
                "extra_stream_minutes_total": 51853,
                "export_gb_total": "0",
                "export_gb_extra": 0,
            },
        }
        summary = BillingSummary.model_validate(data)
        assert summary.access_status == AccessStatus.ACTIVE
        assert summary.plan_code == "starter"
        assert summary.grace_until is None
        assert summary.usage.export_gb_total == "0"
        assert summary.usage.export_gb_total_decimal == Decimal("0")

    def test_billing_summary_with_grace(self) -> None:
        data = {
            "access_status": "GRACE",
            "grace_until": "2026-05-01T00:00:00Z",
            "plan_code": None,
            "current_period_end": None,
            "usage": {
                "extra_stream_minutes_total": 0,
                "export_gb_total": "12.5",
                "export_gb_extra": 3,
            },
        }
        summary = BillingSummary.model_validate(data)
        assert summary.access_status == AccessStatus.GRACE
        assert summary.grace_until is not None
        assert summary.usage.export_gb_total_decimal == Decimal("12.5")


class TestSchemaModels:
    def test_export_schema_list_item(self) -> None:
        """Parses a built-in schema list item from the live API."""
        data = {
            "id": "sch_00000000000000000000000000000001",
            "name": "normalized",
            "stream_category": "trade",
            "is_built_in": True,
            "created_at": "2026-03-05T23:32:01.535516Z",
            "version": 1,
            "has_draft": False,
        }
        item = ExportSchemaListItem.model_validate(data)
        assert item.is_built_in is True
        assert item.stream_category == StreamCategory.TRADE
        assert item.version == 1

    def test_export_schema_with_version_columns(self) -> None:
        """Parses a schema with meta + per-exchange data columns."""
        data = {
            "id": "sch_00000000000000000000000000000001",
            "name": "normalized",
            "stream_category": "trade",
            "is_built_in": True,
            "created_at": "2026-03-05T23:32:01.535516Z",
            "version": 1,
            "has_draft": False,
            "columns": [
                {
                    "output_column": "collection_timestamp_ns",
                    "meta": {"value": "collection_timestamp_ns", "format": "ns"},
                },
                {
                    "output_column": "price",
                    "data": {
                        "binance": {
                            "json": {"path": "data.p", "type": "decimal(18)"},
                        },
                    },
                },
            ],
        }
        schema = ExportSchemaWithVersion.model_validate(data)
        assert len(schema.columns) == 2
        assert schema.columns[0].meta is not None
        assert schema.columns[0].meta.value == "collection_timestamp_ns"
        assert schema.columns[1].data is not None
        assert schema.columns[1].data["binance"].json_ is not None
        assert schema.columns[1].data["binance"].json_.path == "data.p"

    def test_export_schema_without_unfold_or_derive(self) -> None:
        """unfold/derive omitted from response is OK (None)."""
        data = {
            "id": "sch_00000000000000000000000000000001",
            "name": "normalized",
            "stream_category": "trade",
            "is_built_in": True,
            "created_at": "2026-03-05T23:32:01.535516Z",
            "version": 1,
            "has_draft": False,
            "columns": [{"output_column": "ts", "meta": {"value": "collection_timestamp_ns"}}],
        }
        schema = ExportSchemaWithVersion.model_validate(data)
        assert schema.unfold is None
        assert schema.derive is None
