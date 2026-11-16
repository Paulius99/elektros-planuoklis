from datetime import datetime, timezone
from decimal import Decimal

from app.intervals import INTERVAL, LOCAL_TIME_ZONE

TUESDAY = "2026-11-10"


def at(clock: str, day: str = TUESDAY) -> datetime:
    return datetime.fromisoformat(f"{day}T{clock}").replace(tzinfo=LOCAL_TIME_ZONE)


def prices_from(first_interval: str, values: list[str]) -> dict[datetime, Decimal]:
    start = at(first_interval).astimezone(timezone.utc)
    return {start + index * INTERVAL: Decimal(value) for index, value in enumerate(values)}
