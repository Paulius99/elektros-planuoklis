from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class ApplianceRequest:
    name: str
    power_kw: Decimal
    duration_minutes: int
    interruptible: bool
    window_start: datetime
    window_end: datetime


@dataclass(frozen=True)
class AppliancePlan:
    appliance: str
    start_times: list[datetime]
    cost: Decimal
    savings: Decimal
    explanation: str


@dataclass(frozen=True)
class PlanningError:
    appliance: str
    message: str


@dataclass(frozen=True)
class Plan:
    appliance_plans: list[AppliancePlan]
    errors: list[PlanningError]
