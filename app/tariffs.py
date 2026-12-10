from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from decimal import Decimal

METER_CLOCK = timezone(timedelta(hours=2))
SATURDAY = 5
DAY_ZONE_START_HOUR = 7
DAY_ZONE_END_HOUR = 23
MORNING_ZONE_START_HOUR = 5
EVENING_ZONE_START_HOUR = 17
NIGHT_ZONE_START_HOUR = 22


class TariffStrategy(ABC):

    def __init__(self, margin: Decimal, vat: Decimal):
        self._margin = margin
        self._vat = vat

    def final_price(self, interval_start: datetime, exchange_price: Decimal) -> Decimal:
        supplier_price = (exchange_price + self._margin) * (1 + self._vat)
        return supplier_price + self.zone_price(interval_start)

    @abstractmethod
    def zone_price(self, interval_start: datetime) -> Decimal:
        ...


class OneZoneTariff(TariffStrategy):

    def __init__(self, price: Decimal, margin: Decimal, vat: Decimal):
        super().__init__(margin, vat)
        self._price = price

    def zone_price(self, interval_start: datetime) -> Decimal:
        return self._price


class TwoZoneTariff(TariffStrategy):

    def __init__(self, day_price: Decimal, night_price: Decimal, margin: Decimal, vat: Decimal):
        super().__init__(margin, vat)
        self._day_price = day_price
        self._night_price = night_price

    def zone_price(self, interval_start: datetime) -> Decimal:
        if self._is_day_zone(interval_start.astimezone(METER_CLOCK)):
            return self._day_price
        return self._night_price

    def _is_day_zone(self, meter_time: datetime) -> bool:
        is_working_day = meter_time.weekday() < SATURDAY
        return is_working_day and DAY_ZONE_START_HOUR <= meter_time.hour < DAY_ZONE_END_HOUR


class FourZoneTariff(TariffStrategy):

    def __init__(
        self,
        morning_price: Decimal,
        day_price: Decimal,
        evening_price: Decimal,
        night_price: Decimal,
        margin: Decimal,
        vat: Decimal,
    ):
        super().__init__(margin, vat)
        self._morning_price = morning_price
        self._day_price = day_price
        self._evening_price = evening_price
        self._night_price = night_price

    def zone_price(self, interval_start: datetime) -> Decimal:
        meter_time = interval_start.astimezone(METER_CLOCK)
        if meter_time.weekday() < SATURDAY:
            return self._working_day_price(meter_time.hour)
        return self._weekend_price(meter_time.hour)

    def _working_day_price(self, hour: int) -> Decimal:
        if MORNING_ZONE_START_HOUR <= hour < DAY_ZONE_START_HOUR:
            return self._morning_price
        if DAY_ZONE_START_HOUR <= hour < EVENING_ZONE_START_HOUR:
            return self._day_price
        if EVENING_ZONE_START_HOUR <= hour < NIGHT_ZONE_START_HOUR:
            return self._evening_price
        return self._night_price

    def _weekend_price(self, hour: int) -> Decimal:
        if DAY_ZONE_START_HOUR <= hour < NIGHT_ZONE_START_HOUR:
            return self._day_price
        return self._night_price


TARIFF_CLASSES = {
    "one_zone": OneZoneTariff,
    "two_zones": TwoZoneTariff,
    "four_zones": FourZoneTariff,
}


def create_tariff(plan: str, margin: Decimal, config: dict) -> TariffStrategy:
    zone_prices = {name: Decimal(price) for name, price in config["zone_prices"][plan].items()}
    return TARIFF_CLASSES[plan](margin=margin, vat=Decimal(config["vat"]), **zone_prices)
