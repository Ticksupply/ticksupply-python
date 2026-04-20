"""Tests for sync and async clients."""

from datetime import datetime, timezone

import pytest
from pytest_httpx import HTTPXMock

from ticksupply import AsyncClient, Client
from ticksupply.exceptions import AuthenticationError, NotFoundError, RateLimitError, ServerError


class TestClientConfig:
    """Test client configuration."""

    def test_client_requires_api_key(self) -> None:
        """Client raises ValueError when no API key provided."""
        with pytest.raises(ValueError, match="API key is required"):
            Client()

    def test_client_with_explicit_api_key(self, api_key: str) -> None:
        """Client accepts explicit API key."""
        client = Client(api_key=api_key)
        assert client._config.api_key == api_key
        client.close()

    def test_client_with_custom_config(self, api_key: str, base_url: str) -> None:
        """Client accepts custom configuration."""
        client = Client(
            api_key=api_key,
            base_url=base_url,
            timeout=60.0,
            max_retries=5,
        )
        assert client._config.base_url == base_url
        assert client._config.timeout == 60.0
        assert client._config.max_retries == 5
        client.close()

    def test_client_context_manager(self, api_key: str) -> None:
        """Client works as context manager."""
        with Client(api_key=api_key) as client:
            assert client._http_client._client is None  # Lazy init


class TestSyncClient:
    """Test synchronous client operations."""

    def test_list_exchanges(self, httpx_mock: HTTPXMock, api_key: str, base_url: str) -> None:
        """Client can list exchanges (response shape matches live API)."""
        httpx_mock.add_response(
            method="GET",
            url=f"{base_url}/exchanges",
            json=[
                {"code": "binance", "display_name": "Binance"},
                {"code": "okx_spot", "display_name": "OKX Spot"},
            ],
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            exchanges = client.exchanges.list()

        assert len(exchanges) == 2
        assert exchanges[0].code == "binance"

    def test_list_instruments(self, httpx_mock: HTTPXMock, api_key: str, base_url: str) -> None:
        httpx_mock.add_response(
            method="GET",
            url=f"{base_url}/exchanges/binance/instruments?search=BTC&limit=10",
            json={
                "items": [
                    {"symbol": "BTCUSDT", "base": "BTC", "quote": "USDT"},
                ],
                "total": 1,
                "limit": 10,
                "next_page_token": None,
            },
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            result = client.exchanges.list_instruments("binance", search="BTC", limit=10)

        assert len(result.items) == 1
        assert result.items[0].symbol == "BTCUSDT"
        assert result.has_next is False

    def test_create_subscription(self, httpx_mock: HTTPXMock, api_key: str, base_url: str) -> None:
        httpx_mock.add_response(
            method="POST",
            url=f"{base_url}/subscriptions",
            json={
                "id": "sub_123",
                "status": "active",
                "datastream": {
                    "datastream_id": 100,
                    "exchange": "binance",
                    "instrument": "BTCUSDT",
                    "stream_type": "trades",
                    "wire_format": "json",
                },
                "created_at": "2025-01-01T00:00:00Z",
                "spans": [],
            },
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            sub = client.subscriptions.create(datastream_id=100)

        assert sub.id == "sub_123"
        assert sub.status.value == "active"

    def test_create_subscription_with_idempotency_key(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        """Idempotency-Key header is sent when provided."""
        httpx_mock.add_response(
            method="POST",
            url=f"{base_url}/subscriptions",
            match_headers={"Idempotency-Key": "test-key-1"},
            json={
                "id": "sub_123",
                "status": "active",
                "datastream": {
                    "datastream_id": 100,
                    "exchange": "binance",
                    "instrument": "BTCUSDT",
                    "stream_type": "trades",
                    "wire_format": "json",
                },
                "created_at": "2025-01-01T00:00:00Z",
                "spans": [],
            },
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            client.subscriptions.create(datastream_id=100, idempotency_key="test-key-1")

    def test_create_export(self, httpx_mock: HTTPXMock, api_key: str, base_url: str) -> None:
        httpx_mock.add_response(
            method="POST",
            url=f"{base_url}/exports",
            json={
                "id": "exp_123",
                "datastream_id": 100,
                "start_time": 1735689600000000000,
                "end_time": 1735776000000000000,
                "format": "csv",
                "status": "queued",
                "created_at": "2025-01-01T00:00:00Z",
                "finished_at": None,
            },
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            start = datetime(2025, 1, 1, tzinfo=timezone.utc)
            end = datetime(2025, 1, 2, tzinfo=timezone.utc)
            job = client.exports.create(100, start, end)

        assert job.id == "exp_123"
        assert job.status.value == "queued"

    def test_create_export_with_int_and_str_timestamps(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        """Exports.create accepts int nanoseconds and ISO 8601 strings."""
        httpx_mock.add_response(
            method="POST",
            url=f"{base_url}/exports",
            json={
                "id": "exp_abc",
                "datastream_id": 100,
                "start_time": 1735689600000000000,
                "end_time": 1735776000000000000,
                "format": "csv",
                "status": "queued",
                "created_at": "2025-01-01T00:00:00Z",
                "finished_at": None,
            },
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            # int start, ISO 8601 end
            job = client.exports.create(
                100,
                1735689600000000000,
                "2025-01-02T00:00:00Z",
            )

        assert job.id == "exp_abc"
        # Verify payload encoded int to string (precision preservation)
        request = httpx_mock.get_request()
        assert request is not None
        body = request.read()
        assert (
            b'"start_time": "1735689600000000000"' in body
            or b'"start_time":"1735689600000000000"' in body
        )
        assert b'"2025-01-02T00:00:00Z"' in body

    def test_create_export_with_schema_string(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        """Exports.create includes `schema` in payload when provided."""
        httpx_mock.add_response(
            method="POST",
            url=f"{base_url}/exports",
            json={
                "id": "exp_sch",
                "datastream_id": 100,
                "start_time": 0,
                "end_time": 1,
                "format": "csv",
                "status": "queued",
                "created_at": "2025-01-01T00:00:00Z",
                "finished_at": None,
            },
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            client.exports.create(100, 0, 1, schema="normalized")

        request = httpx_mock.get_request()
        assert request is not None
        assert (
            b'"schema": "normalized"' in request.read()
            or b'"schema":"normalized"' in request.read()
        )

    def test_error_handling_not_found(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        """Client raises NotFoundError for 404 with request_id from header."""
        httpx_mock.add_response(
            method="GET",
            url=f"{base_url}/subscriptions/invalid-uuid",
            status_code=404,
            headers={"X-Request-Id": "req_abc123"},
            json={
                "error": {
                    "code": "not_found",
                    "message": "Subscription not found",
                }
            },
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(NotFoundError) as exc_info:
                client.subscriptions.get("invalid-uuid")

        assert exc_info.value.code == "not_found"
        assert exc_info.value.http_status == 404
        assert exc_info.value.request_id == "req_abc123"

    def test_error_handling_auth(self, httpx_mock: HTTPXMock, api_key: str, base_url: str) -> None:
        httpx_mock.add_response(
            method="GET",
            url=f"{base_url}/exchanges",
            status_code=401,
            json={
                "error": {
                    "code": "unauthenticated",
                    "message": "Invalid API key",
                }
            },
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(AuthenticationError):
                client.exchanges.list()

    def test_error_handling_rate_limit(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        httpx_mock.add_response(
            method="GET",
            url=f"{base_url}/exchanges",
            status_code=429,
            headers={"Retry-After": "60"},
            json={
                "error": {
                    "code": "rate_limited",
                    "message": "Too many requests",
                }
            },
        )

        with Client(api_key=api_key, base_url=base_url, max_retries=0) as client:
            with pytest.raises(RateLimitError) as exc_info:
                client.exchanges.list()

        assert exc_info.value.retry_after == 60

    def test_server_error_retries_then_succeeds(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        """Transient 500/503 are retried and the eventual 200 is returned."""
        url = f"{base_url}/exchanges"
        httpx_mock.add_response(
            method="GET",
            url=url,
            status_code=500,
            json={"error": {"code": "internal", "message": "boom"}},
        )
        httpx_mock.add_response(
            method="GET",
            url=url,
            status_code=503,
            json={"error": {"code": "unavailable", "message": "try again"}},
        )
        httpx_mock.add_response(
            method="GET",
            url=url,
            json=[{"code": "binance", "display_name": "Binance"}],
        )

        with Client(api_key=api_key, base_url=base_url, max_retries=3) as client:
            exchanges = client.exchanges.list()

        assert len(exchanges) == 1
        assert len(httpx_mock.get_requests()) == 3

    def test_server_error_exhausts_retries(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        """Persistent 5xx eventually surfaces as ServerError after max_retries+1 attempts."""
        url = f"{base_url}/exchanges"
        for _ in range(3):
            httpx_mock.add_response(
                method="GET",
                url=url,
                status_code=500,
                json={"error": {"code": "internal", "message": "boom"}},
            )

        with Client(api_key=api_key, base_url=base_url, max_retries=2) as client:
            with pytest.raises(ServerError):
                client.exchanges.list()

        assert len(httpx_mock.get_requests()) == 3


class TestBilling:
    """Billing resource end-to-end."""

    def test_get_summary(self, httpx_mock: HTTPXMock, api_key: str, base_url: str) -> None:
        httpx_mock.add_response(
            method="GET",
            url=f"{base_url}/billing/summary",
            json={
                "access_status": "ACTIVE",
                "plan_code": "starter",
                "current_period_end": "2026-05-12T23:34:19Z",
                "usage": {
                    "extra_stream_minutes_total": 51853,
                    "export_gb_total": "0",
                    "export_gb_extra": 0,
                },
            },
        )

        with Client(api_key=api_key, base_url=base_url) as client:
            summary = client.billing.get_summary()

        assert summary.access_status.value == "ACTIVE"
        assert summary.plan_code == "starter"


class TestExportSchemas:
    """Export schemas resource end-to-end."""

    def test_list_schemas(self, httpx_mock: HTTPXMock, api_key: str, base_url: str) -> None:
        httpx_mock.add_response(
            method="GET",
            url=f"{base_url}/export-schemas",
            json=[
                {
                    "id": "sch_00000000000000000000000000000001",
                    "name": "normalized",
                    "stream_category": "trade",
                    "is_built_in": True,
                    "created_at": "2026-03-05T23:32:01.535516Z",
                    "version": 1,
                    "has_draft": False,
                },
            ],
        )
        with Client(api_key=api_key, base_url=base_url) as client:
            items = client.export_schemas.list()
        assert len(items) == 1
        assert items[0].is_built_in is True

    def test_create_schema(self, httpx_mock: HTTPXMock, api_key: str, base_url: str) -> None:
        httpx_mock.add_response(
            method="POST",
            url=f"{base_url}/export-schemas",
            status_code=201,
            json={
                "id": "sch_user0000000000000000000000001",
                "name": "my_trades",
                "stream_category": "trade",
                "is_built_in": False,
                "created_at": "2026-04-18T00:00:00Z",
                "version": 1,
                "has_draft": False,
                "columns": [
                    {
                        "output_column": "ts",
                        "meta": {"value": "collection_timestamp_ns", "format": "ns"},
                    },
                ],
            },
        )
        with Client(api_key=api_key, base_url=base_url) as client:
            schema = client.export_schemas.create(
                name="my_trades",
                stream_category="trade",
                columns=[
                    {
                        "output_column": "ts",
                        "meta": {"value": "collection_timestamp_ns", "format": "ns"},
                    }
                ],
            )
        assert schema.is_built_in is False
        assert schema.version == 1

    def test_publish_draft(self, httpx_mock: HTTPXMock, api_key: str, base_url: str) -> None:
        httpx_mock.add_response(
            method="POST",
            url=f"{base_url}/export-schemas/sch_abc/publish",
            json={
                "id": "sch_abc",
                "name": "x",
                "stream_category": "trade",
                "is_built_in": False,
                "created_at": "2026-04-18T00:00:00Z",
                "version": 2,
                "has_draft": False,
                "columns": [{"output_column": "ts", "meta": {"value": "collection_timestamp_ns"}}],
            },
        )
        with Client(api_key=api_key, base_url=base_url) as client:
            schema = client.export_schemas.publish_draft("sch_abc")
        assert schema.version == 2
        assert schema.has_draft is False


class TestAsyncClient:
    """Test asynchronous client operations."""

    @pytest.mark.asyncio
    async def test_async_client_context_manager(self, api_key: str) -> None:
        async with AsyncClient(api_key=api_key) as client:
            assert client._http_client._client is None

    @pytest.mark.asyncio
    async def test_async_list_exchanges(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        httpx_mock.add_response(
            method="GET",
            url=f"{base_url}/exchanges",
            json=[{"code": "binance", "display_name": "Binance"}],
        )

        async with AsyncClient(api_key=api_key, base_url=base_url) as client:
            exchanges = await client.exchanges.list()

        assert exchanges[0].code == "binance"

    @pytest.mark.asyncio
    async def test_async_create_subscription(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        httpx_mock.add_response(
            method="POST",
            url=f"{base_url}/subscriptions",
            json={
                "id": "sub_456",
                "status": "active",
                "datastream": {
                    "datastream_id": 200,
                    "exchange": "okx_spot",
                    "instrument": "ETHUSDT",
                    "stream_type": "trades",
                    "wire_format": "json",
                },
                "created_at": "2025-01-01T00:00:00Z",
                "spans": [],
            },
        )

        async with AsyncClient(api_key=api_key, base_url=base_url) as client:
            sub = await client.subscriptions.create(datastream_id=200)

        assert sub.id == "sub_456"

    @pytest.mark.asyncio
    async def test_async_error_handling(
        self, httpx_mock: HTTPXMock, api_key: str, base_url: str
    ) -> None:
        httpx_mock.add_response(
            method="GET",
            url=f"{base_url}/subscriptions/bad-uuid",
            status_code=404,
            headers={"X-Request-Id": "req_xyz"},
            json={"error": {"code": "not_found", "message": "Not found"}},
        )

        async with AsyncClient(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(NotFoundError) as exc_info:
                await client.subscriptions.get("bad-uuid")
        assert exc_info.value.request_id == "req_xyz"


class TestResourceProperties:
    """Test that client exposes resources as properties."""

    def test_sync_client_resources(self, api_key: str) -> None:
        with Client(api_key=api_key) as client:
            assert hasattr(client, "exchanges")
            assert hasattr(client, "subscriptions")
            assert hasattr(client, "exports")
            assert hasattr(client, "export_schemas")
            assert hasattr(client, "availability")
            assert hasattr(client, "billing")

    @pytest.mark.asyncio
    async def test_async_client_resources(self, api_key: str) -> None:
        async with AsyncClient(api_key=api_key) as client:
            assert hasattr(client, "exchanges")
            assert hasattr(client, "subscriptions")
            assert hasattr(client, "exports")
            assert hasattr(client, "export_schemas")
            assert hasattr(client, "availability")
            assert hasattr(client, "billing")
