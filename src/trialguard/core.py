"""Date math, status, and reminder logic."""
from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass, field
from datetime import date
from typing import Iterable, List, Optional, Tuple
from uuid import uuid4

STATUS_ACTIVE = "active"
STATUS_ENDING = "ending"
STATUS_CANCELED = "canceled"
STATUS_EXPIRED = "expired"

DEFAULT_WARN_DAYS = (7, 3, 1)


def parse_date(value: str) -> date:
    """Parse an ISO date (YYYY-MM-DD)."""
    return date.fromisoformat(str(value).strip())


def add_months(start: date, months: int) -> date:
    """Add calendar months, clamping the day to the target month length."""
    if months < 0:
        raise ValueError("months must be >= 0")
    total = start.month - 1 + months
    year = start.year + total // 12
    month = total % 12 + 1
    day = min(start.day, monthrange(year, month)[1])
    return date(year, month, day)


def parse_warn_days(value: str) -> Tuple[int, ...]:
    """Parse '7,3,1' into a sorted tuple of positive ints."""
    days = []
    for chunk in str(value).replace(" ", "").split(","):
        if not chunk:
            continue
        n = int(chunk)
        if n < 0:
            raise ValueError("warn days must be >= 0")
        days.append(n)
    if not days:
        raise ValueError("at least one warn day is required")
    return tuple(sorted(set(days), reverse=True))


@dataclass
class Account:
    email: str
    start: str
    months: int
    service: str = "Google AI Pro"
    price: float = 0.0
    currency: str = "IDR"
    canceled: bool = False
    notes: str = ""
    id: str = field(default_factory=lambda: uuid4().hex[:8])

    def __post_init__(self) -> None:
        self.email = self.email.strip()
        self.start = str(self.start).strip()
        self.months = int(self.months)
        self.price = float(self.price)
        self.currency = (self.currency or "").strip().upper() or "IDR"
        if not self.email:
            raise ValueError("email is required")
        if "@" not in self.email:
            raise ValueError("email looks invalid: %r" % self.email)
        if self.months <= 0:
            raise ValueError("months must be > 0")
        parse_date(self.start)

    # -- dates ------------------------------------------------------------
    @property
    def start_date(self) -> date:
        return parse_date(self.start)

    @property
    def end_date(self) -> date:
        return add_months(self.start_date, self.months)

    def days_left(self, today: Optional[date] = None) -> int:
        today = today or date.today()
        return (self.end_date - today).days

    # -- status -----------------------------------------------------------
    def status(self, today: Optional[date] = None,
               warn_days: Iterable[int] = DEFAULT_WARN_DAYS) -> str:
        left = self.days_left(today)
        if left < 0:
            return STATUS_EXPIRED
        if self.canceled:
            return STATUS_CANCELED
        if left <= max(warn_days):
            return STATUS_ENDING
        return STATUS_ACTIVE

    def is_due(self, today: Optional[date] = None,
               warn_days: Iterable[int] = DEFAULT_WARN_DAYS) -> bool:
        """True when a reminder should fire today."""
        left = self.days_left(today)
        if left < 0 or self.canceled:
            return False
        return left in set(warn_days)

    def describe(self, today: Optional[date] = None) -> str:
        left = self.days_left(today)
        state = self.status(today)
        if state == STATUS_EXPIRED:
            when = "expired %d days ago" % abs(left)
        else:
            when = "%d days left" % left
        return "%s | %s | ends %s (%s) | %s" % (
            self.email, self.service, self.end_date.isoformat(), when, state)

    # -- serialization ----------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "service": self.service,
            "start": self.start,
            "months": self.months,
            "price": self.price,
            "currency": self.currency,
            "canceled": self.canceled,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Account":
        return cls(
            email=data.get("email", ""),
            start=data.get("start", ""),
            months=data.get("months", 1),
            service=data.get("service", "Google AI Pro"),
            price=data.get("price", 0),
            currency=data.get("currency", "IDR"),
            canceled=bool(data.get("canceled", False)),
            notes=data.get("notes", ""),
            id=data.get("id") or uuid4().hex[:8],
        )


def sort_accounts(accounts: List[Account]) -> List[Account]:
    return sorted(accounts, key=lambda a: (a.end_date, a.email.lower()))
