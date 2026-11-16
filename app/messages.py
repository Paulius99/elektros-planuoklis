from datetime import datetime
from decimal import Decimal

from app.intervals import INTERVAL, LOCAL_TIME_ZONE


def duration_exceeds_window(needed: int, available: int) -> str:
    return f"Trukmė viršija langą: reikia {needed} intervalų, lange yra {available}"


def price_missing(interval_start: datetime) -> str:
    return f"Lange trūksta kainos: {_clock(interval_start)}"


def plan_explanation(
    appliance: str,
    start_times: list[datetime],
    cost: Decimal,
    savings: Decimal,
    window_start: datetime,
) -> str:
    return (
        f"{appliance} {_periods(start_times)}, {_euros(cost)}, "
        f"sutaupyta {_euros(savings)} palyginus su paleidimu {_clock(window_start)}."
    )


def _periods(start_times: list[datetime]) -> str:
    periods = []
    for start in start_times:
        if periods and periods[-1][1] == start:
            periods[-1][1] = start + INTERVAL
        else:
            periods.append([start, start + INTERVAL])
    return ", ".join(f"{_clock(begin)}-{_clock(end)}" for begin, end in periods)


def _clock(moment: datetime) -> str:
    return moment.astimezone(LOCAL_TIME_ZONE).strftime("%H:%M")


def _euros(amount: Decimal) -> str:
    return f"{amount.normalize():f}".replace(".", ",") + " €"
