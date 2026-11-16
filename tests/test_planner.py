from decimal import Decimal

from app.models import AppliancePlan, ApplianceRequest, PlanningError
from app.planner import Planner
from app.tariffs import OneZoneTariff, TwoZoneTariff
from tests.helpers import at, prices_from

ZERO = Decimal("0")
NO_EXTRA_COSTS = OneZoneTariff(price=ZERO, margin=ZERO, vat=ZERO)


def test_uninterruptible_appliance_runs_in_cheapest_block():
    prices = prices_from("00:00", ["0.10", "0.08", "0.05", "0.04", "0.06", "0.09", "0.12", "0.11"])
    dishwasher = ApplianceRequest(
        name="Indaplovė",
        power_kw=Decimal("2"),
        duration_minutes=30,
        interruptible=False,
        window_start=at("00:00"),
        window_end=at("02:00"),
    )

    plan = Planner(NO_EXTRA_COSTS, prices).plan([dishwasher])

    assert plan.appliance_plans == [
        AppliancePlan(
            appliance="Indaplovė",
            start_times=[at("00:30"), at("00:45")],
            cost=Decimal("0.045"),
            savings=Decimal("0.045"),
            explanation="Indaplovė 00:30-01:00, 0,045 €, sutaupyta 0,045 € palyginus su paleidimu 00:00.",
        )
    ]


def test_cheaper_network_zone_outweighs_cheaper_exchange_price():
    tariff = TwoZoneTariff(
        day_price=Decimal("0.12947"),
        night_price=Decimal("0.07139"),
        margin=ZERO,
        vat=Decimal("0.21"),
    )
    prices = prices_from("22:45", ["0.050", "0.060"])
    heater = ApplianceRequest(
        name="Šildytuvas",
        power_kw=Decimal("1"),
        duration_minutes=15,
        interruptible=False,
        window_start=at("22:45"),
        window_end=at("23:15"),
    )

    plan = Planner(tariff, prices).plan([heater])

    chosen = plan.appliance_plans[0]
    assert chosen.start_times == [at("23:00")]
    assert chosen.cost == Decimal("0.0359975")


def test_interruptible_appliance_takes_cheapest_intervals_and_earlier_one_on_equal_price():
    prices = prices_from("02:00", ["0.05", "0.04", "0.03", "0.03", "0.04", "0.06", "0.07", "0.08"])
    boiler = ApplianceRequest(
        name="Boileris",
        power_kw=Decimal("3"),
        duration_minutes=45,
        interruptible=True,
        window_start=at("02:00"),
        window_end=at("04:00"),
    )

    plan = Planner(NO_EXTRA_COSTS, prices).plan([boiler])

    assert plan.appliance_plans == [
        AppliancePlan(
            appliance="Boileris",
            start_times=[at("02:15"), at("02:30"), at("02:45")],
            cost=Decimal("0.075"),
            savings=Decimal("0.015"),
            explanation="Boileris 02:15-03:00, 0,075 €, sutaupyta 0,015 € palyginus su paleidimu 02:00.",
        )
    ]


def test_duration_longer_than_window_is_an_error():
    electric_car = ApplianceRequest(
        name="Elektromobilis",
        power_kw=Decimal("7.4"),
        duration_minutes=360,
        interruptible=True,
        window_start=at("01:00"),
        window_end=at("05:00"),
    )

    plan = Planner(NO_EXTRA_COSTS, {}).plan([electric_car])

    assert plan.errors == [
        PlanningError("Elektromobilis", "Trukmė viršija langą: reikia 24 intervalų, lange yra 16")
    ]


def test_missing_price_fails_only_that_appliance():
    prices = prices_from("00:00", ["0.10", "0.08", "0.05", "0.04"])
    dishwasher = ApplianceRequest(
        name="Indaplovė",
        power_kw=Decimal("2"),
        duration_minutes=30,
        interruptible=False,
        window_start=at("00:00"),
        window_end=at("01:00"),
    )
    boiler = ApplianceRequest(
        name="Boileris",
        power_kw=Decimal("3"),
        duration_minutes=45,
        interruptible=True,
        window_start=at("00:30"),
        window_end=at("01:30"),
    )

    plan = Planner(NO_EXTRA_COSTS, prices).plan([dishwasher, boiler])

    assert plan.errors == [PlanningError("Boileris", "Lange trūksta kainos: 01:00")]
    assert [appliance_plan.appliance for appliance_plan in plan.appliance_plans] == ["Indaplovė"]


def test_uninterruptible_appliance_starts_earlier_when_blocks_cost_the_same():
    prices = prices_from("00:00", ["0.05", "0.03", "0.05", "0.03"])
    heater = ApplianceRequest(
        name="Šildytuvas",
        power_kw=Decimal("1"),
        duration_minutes=15,
        interruptible=False,
        window_start=at("00:00"),
        window_end=at("01:00"),
    )

    plan = Planner(NO_EXTRA_COSTS, prices).plan([heater])

    assert plan.appliance_plans[0].start_times == [at("00:15")]


def test_negative_exchange_price_is_used_like_any_other_price():
    prices = prices_from("00:00", ["0.02", "-0.01", "0.03"])
    heater = ApplianceRequest(
        name="Šildytuvas",
        power_kw=Decimal("1"),
        duration_minutes=15,
        interruptible=False,
        window_start=at("00:00"),
        window_end=at("00:45"),
    )

    plan = Planner(NO_EXTRA_COSTS, prices).plan([heater])

    chosen = plan.appliance_plans[0]
    assert chosen.start_times == [at("00:15")]
    assert chosen.cost == Decimal("-0.0025")
