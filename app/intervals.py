import math
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

INTERVAL_MINUTES = 15
INTERVAL = timedelta(minutes=INTERVAL_MINUTES)
INTERVAL_HOURS = Decimal(INTERVAL_MINUTES) / 60
LOCAL_TIME_ZONE = ZoneInfo("Europe/Vilnius")


def intervals_needed(duration_minutes: int) -> int:
    return math.ceil(duration_minutes / INTERVAL_MINUTES)


def interval_starts(window_start: datetime, window_end: datetime) -> list[datetime]:
    start = window_start.astimezone(timezone.utc)
    end = window_end.astimezone(timezone.utc)
    count = (end - start) // INTERVAL
    return [start + index * INTERVAL for index in range(count)]
