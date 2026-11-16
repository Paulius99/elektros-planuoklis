from datetime import datetime
from decimal import Decimal

from app import messages
from app.intervals import INTERVAL_HOURS, interval_starts, intervals_needed
from app.models import AppliancePlan, ApplianceRequest, Plan, PlanningError
from app.tariffs import TariffStrategy


class Planner:

    def __init__(self, tariff: TariffStrategy, exchange_prices: dict[datetime, Decimal]):
        self._tariff = tariff
        self._exchange_prices = exchange_prices

    def plan(self, requests: list[ApplianceRequest]) -> Plan:
        appliance_plans = []
        errors = []
        for request in requests:
            window = interval_starts(request.window_start, request.window_end)
            needed = intervals_needed(request.duration_minutes)
            error = self._find_error(window, needed)
            if error:
                errors.append(PlanningError(request.name, error))
            else:
                appliance_plans.append(self._plan_appliance(request, window, needed))
        return Plan(appliance_plans, errors)

    def _find_error(self, window: list[datetime], needed: int) -> str | None:
        if needed > len(window):
            return messages.duration_exceeds_window(needed, len(window))
        for interval_start in window:
            if interval_start not in self._exchange_prices:
                return messages.price_missing(interval_start)
        return None

    def _plan_appliance(
        self,
        request: ApplianceRequest,
        window: list[datetime],
        needed: int,
    ) -> AppliancePlan:
        prices = [self._final_price(interval_start) for interval_start in window]
        if request.interruptible:
            chosen = _cheapest_intervals(prices, needed)
        else:
            chosen = _cheapest_block(prices, needed)
        energy_kwh = request.power_kw * INTERVAL_HOURS
        cost = sum(prices[index] for index in chosen) * energy_kwh
        cost_at_window_start = sum(prices[:needed]) * energy_kwh
        savings = cost_at_window_start - cost
        start_times = [window[index] for index in chosen]
        explanation = messages.plan_explanation(request.name, start_times, cost, savings, window[0])
        return AppliancePlan(request.name, start_times, cost, savings, explanation)

    def _final_price(self, interval_start: datetime) -> Decimal:
        return self._tariff.final_price(interval_start, self._exchange_prices[interval_start])


def _cheapest_block(prices: list[Decimal], needed: int) -> list[int]:
    best_start = 0
    for start in range(1, len(prices) - needed + 1):
        if _block_cost(prices, start, needed) < _block_cost(prices, best_start, needed):
            best_start = start
    return list(range(best_start, best_start + needed))


def _block_cost(prices: list[Decimal], start: int, needed: int) -> Decimal:
    return sum(prices[start:start + needed])


def _cheapest_intervals(prices: list[Decimal], needed: int) -> list[int]:
    cheapest_first = sorted(range(len(prices)), key=lambda index: (prices[index], index))
    return sorted(cheapest_first[:needed])
