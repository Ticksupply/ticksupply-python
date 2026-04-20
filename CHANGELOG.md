# Changelog

All notable changes to the `ticksupply` Python client are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-04-20

### Added

- Billing resource (`client.billing`) exposing access status, plan, current-period end, and usage totals.
- Export schemas resource (`client.export_schemas`) for managing custom CSV column mappings, with a draft → publish workflow.
- Idempotency-key support on every mutating request via an optional `idempotency_key` argument.
- Flexible timestamps on `exports.create()`: accepts `datetime`, integer nanoseconds, or ISO 8601 / nanosecond strings.
- Schema selection on `exports.create()` via a `schema` argument (built-in name, schema ID, or inline definition).
- `ExportStatus.DELETED` for exports fetched after deletion (the API returns `status="deleted"` rather than 404).

### Changed

- Errors now carry a `request_id` (from the `X-Request-Id` response header) and structured `details` for programmatic handling.
- Retries now cover transient 5xx server errors in addition to network and rate-limit errors.
- `Client` and `AsyncClient` raise `RuntimeError` when used after `close()` / `aclose()` instead of silently recreating the HTTP transport.

### Removed

- **Breaking:** `APIError.trace_id` and `ErrorDetail.trace_id` removed. Use `APIError.request_id` instead; the value is sourced from the `X-Request-Id` response header rather than the response body.

## [0.1.0]

### Added

- Initial release of the Ticksupply Python client.
- Synchronous `Client` and asynchronous `AsyncClient` covering exchanges, subscriptions, exports, and availability resources.
- Configuration via constructor arguments or the `TICKSUPPLY_API_KEY` environment variable.
- Typed error hierarchy (`NotFoundError`, `RateLimitError`, `AuthenticationError`, and related).
- Automatic retries with exponential backoff via `tenacity`.
