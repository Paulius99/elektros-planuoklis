from decimal import Decimal

from app.models import ApplianceRequest
from app.planner import Planner
from app.tariffs import FourZoneTariff, create_tariff
from tests.helpers import at, prices_from

MORNING_PRICE = Decimal("0.08349")
DAY_PRICE = Decimal("0.10406")
EVENING_PRICE = Decimal("0.14641")
NIGHT_PRICE = Decimal("0.06292")
FOUR_ZONES = FourZoneTariff(
    morning_price=MORNING_PRICE,
    day_price=DAY_PRICE,
    evening_price=EVENING_PRICE,
    night_price=NIGHT_PRICE,
    margin=Decimal("0"),
    vat=Decimal("0"),
)
SATURDAY = "2026-11-14"


def test_morning_zone_starts_at_five_on_working_days():
    assert FOUR_ZONES.zone_price(at("04:45")) == NIGHT_PRICE
    assert FOUR_ZONES.zone_price(at("05:00")) == MORNING_PRICE


def test_day_zone_starts_at_seven_on_working_days():
    assert FOUR_ZONES.zone_price(at("06:45")) == MORNING_PRICE
    assert FOUR_ZONES.zone_price(at("07:00")) == DAY_PRICE


def test_evening_zone_starts_at_seventeen_on_working_days():
    assert FOUR_ZONES.zone_price(at("16:45")) == DAY_PRICE
    assert FOUR_ZONES.zone_price(at("17:00")) == EVENING_PRICE


def test_night_zone_starts_at_twenty_two_on_working_days():
    assert FOUR_ZONES.zone_price(at("21:45")) == EVENING_PRICE
    assert FOUR_ZONES.zone_price(at("22:00")) == NIGHT_PRICE


def test_weekend_has_no_morning_and_evening_zones():
    assert FOUR_ZONES.zone_price(at("05:30", SATURDAY)) == NIGHT_PRICE
    assert FOUR_ZONES.zone_price(at("18:00", SATURDAY)) == DAY_PRICE


def test_four_zone_plan_is_created_from_config():
    config = {
        "vat": "0.21",
        "zone_prices": {
            "four_zones": {
                "morning_price": "0.08349",
                "day_price": "0.10406",
                "evening_price": "0.14641",
                "night_price": "0.06292",
            }
        },
    }

    tariff = create_tariff("four_zones", Decimal("0.01"), config)

    assert isinstance(tariff, FourZoneTariff)


def test_cheaper_night_zone_outweighs_cheaper_exchange_price():
    tariff = FourZoneTariff(
        morning_price=MORNING_PRICE,
        day_price=DAY_PRICE,
        evening_price=EVENING_PRICE,
        night_price=NIGHT_PRICE,
        margin=Decimal("0"),
        vat=Decimal("0.21"),
    )
    prices = prices_from("21:45", ["0.050", "0.060"])
    heater = ApplianceRequest(
        name="Šildytuvas",
        power_kw=Decimal("1"),
        duration_minutes=15,
        interruptible=False,
        window_start=at("21:45"),
        window_end=at("22:15"),
    )

    plan = Planner(tariff, prices).plan([heater])

    chosen = plan.appliance_plans[0]
    assert chosen.start_times == [at("22:00")]
    assert chosen.cost == Decimal("0.03388")
