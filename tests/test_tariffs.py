from decimal import Decimal

from app.tariffs import OneZoneTariff, TwoZoneTariff
from tests.helpers import at

DAY_PRICE = Decimal("0.12947")
NIGHT_PRICE = Decimal("0.07139")
TWO_ZONES = TwoZoneTariff(day_price=DAY_PRICE, night_price=NIGHT_PRICE, margin=Decimal("0"), vat=Decimal("0"))
SATURDAY = "2026-11-14"
SUMMER_WEDNESDAY = "2026-07-01"


def test_final_price_adds_margin_vat_and_zone_price():
    tariff = OneZoneTariff(price=Decimal("0.11132"), margin=Decimal("0.01"), vat=Decimal("0.21"))

    final_price = tariff.final_price(at("12:00"), Decimal("0.05"))

    assert final_price == Decimal("0.18392")


def test_day_zone_starts_at_seven_on_working_days():
    assert TWO_ZONES.zone_price(at("06:45")) == NIGHT_PRICE
    assert TWO_ZONES.zone_price(at("07:00")) == DAY_PRICE


def test_night_zone_starts_at_twenty_three_on_working_days():
    assert TWO_ZONES.zone_price(at("22:45")) == DAY_PRICE
    assert TWO_ZONES.zone_price(at("23:00")) == NIGHT_PRICE


def test_weekend_is_night_zone_all_day():
    assert TWO_ZONES.zone_price(at("12:00", SATURDAY)) == NIGHT_PRICE


def test_summer_time_moves_zones_one_hour_later():
    assert TWO_ZONES.zone_price(at("07:30", SUMMER_WEDNESDAY)) == NIGHT_PRICE
    assert TWO_ZONES.zone_price(at("08:00", SUMMER_WEDNESDAY)) == DAY_PRICE
