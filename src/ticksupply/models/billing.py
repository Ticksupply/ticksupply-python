"""Billing summary models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
from enum import Enum

from pydantic import field_validator

from ticksupply.models.common import BaseAPIModel


class AccessStatus(str, Enum):
    """Current access state for an account."""

    ACTIVE = "ACTIVE"
    TRIALING = "TRIALING"
    GRACE = "GRACE"
    SUSPENDED = "SUSPENDED"
    NONE = "NONE"


class BillingUsage(BaseAPIModel):
    """Usage totals for the current billing period.

    Attributes:
        extra_stream_minutes_total: Minutes of concurrent stream usage beyond
            the plan's included allowance. ``0`` on plans without overage.
        export_gb_total: Total size of successful exports this period, in GiB
            (1 GiB = 1024 MiB). Returned by the API as a decimal string to
            avoid float precision loss. Use :attr:`export_gb_total_decimal`
            for arithmetic.
        export_gb_extra: Export GiB beyond the included allowance, rounded up
            to a whole GiB. ``0`` when within the allowance.
    """

    extra_stream_minutes_total: int
    export_gb_total: str
    export_gb_extra: int

    @field_validator("export_gb_total")
    @classmethod
    def _validate_export_gb_total(cls, v: str) -> str:
        """Reject non-decimal strings at parse time, not at .decimal access."""
        try:
            Decimal(v)
        except InvalidOperation as e:
            raise ValueError(f"export_gb_total is not a valid decimal string: {v!r}") from e
        return v

    @property
    def export_gb_total_decimal(self) -> Decimal:
        """Parse :attr:`export_gb_total` as a :class:`~decimal.Decimal`."""
        return Decimal(self.export_gb_total)


class BillingSummary(BaseAPIModel):
    """Billing state and usage for the current period.

    Attributes:
        access_status: Current access state. See :class:`AccessStatus`.
        grace_until: When the grace period ends (only set when
            ``access_status`` is ``GRACE``).
        plan_code: Plan identifier (e.g., ``trial``, ``starter``, ``pro``).
            ``None`` if the account has no plan.
        current_period_end: End of the current billing period. ``None`` if
            the account has no active subscription.
        usage: Usage totals for the current billing period.
    """

    access_status: AccessStatus
    grace_until: datetime | None = None
    plan_code: str | None = None
    current_period_end: datetime | None = None
    usage: BillingUsage
