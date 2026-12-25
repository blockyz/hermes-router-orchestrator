"""Honest accounting semantics.

ACTUAL, ESTIMATED, and UNKNOWN remain distinct.
UNKNOWN is never zero.
"""

from dataclasses import dataclass
from enum import Enum


class AccountingStatus(str, Enum):
    """Accounting status."""
    ACTUAL = "ACTUAL"
    ESTIMATED = "ESTIMATED"
    UNKNOWN = "UNKNOWN"


class AccountingValidationError(Exception):
    """Raised when accounting invariants are violated."""
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


@dataclass
class TokenUsage:
    """Token usage with explicit accounting status.

    Rules:
    - ACTUAL: value is required (non-negative integer)
    - ESTIMATED: value is required (non-negative integer)
    - UNKNOWN: value must be None
    """
    value: int | None = None
    accounting_status: AccountingStatus = AccountingStatus.UNKNOWN
    provenance: str = "unavailable"

    def __post_init__(self):
        try:
            self.accounting_status = AccountingStatus(self.accounting_status)
        except ValueError as exc:
            raise AccountingValidationError(["Invalid accounting status"]) from exc
        if self.value is not None and type(self.value) is not int and (
            self.accounting_status != AccountingStatus.UNKNOWN
        ):
            raise AccountingValidationError(["Token count must be an integer"])
        if self.accounting_status == AccountingStatus.UNKNOWN:
            self.value = None
        elif self.accounting_status in (AccountingStatus.ACTUAL, AccountingStatus.ESTIMATED):
            if self.value is None:
                raise AccountingValidationError([
                    f"{self.accounting_status.value} requires a non-null value"
                ])
            if self.value < 0:
                raise AccountingValidationError([
                    f"{self.accounting_status.value} value must be non-negative, got {self.value}"
                ])

    def to_dict(self) -> dict:
        return {
            "value": self.value,
            "accounting_status": self.accounting_status.value,
            "provenance": self.provenance,
        }


@dataclass
class AccountableTotal:
    """Aggregated accounting total.

    Keeps ACTUAL and ESTIMATED separate.
    """
    actual_total: int = 0
    estimated_total: int = 0
    has_unknown: bool = False
    actual_count: int = 0
    estimated_count: int = 0
    unknown_count: int = 0

    def add(self, usage: TokenUsage):
        """Add a TokenUsage to this total."""
        if usage.accounting_status == AccountingStatus.ACTUAL:
            if usage.value is not None:
                self.actual_total += usage.value
                self.actual_count += 1
        elif usage.accounting_status == AccountingStatus.ESTIMATED:
            if usage.value is not None:
                self.estimated_total += usage.value
                self.estimated_count += 1
        else:  # UNKNOWN
            self.has_unknown = True
            self.unknown_count += 1

    def to_dict(self) -> dict:
        result = {
            "actual_total": self.actual_total,
            "actual_count": self.actual_count,
            "estimated_total": self.estimated_total,
            "estimated_count": self.estimated_count,
            "has_unknown": self.has_unknown,
            "unknown_count": self.unknown_count,
        }
        return result
