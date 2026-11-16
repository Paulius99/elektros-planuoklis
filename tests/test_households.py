from decimal import Decimal

from app.households import Appliance, Household, HouseholdRepository

FIRST_HOUSEHOLD = 1
SECOND_HOUSEHOLD = 2
DISHWASHER = Appliance(1, FIRST_HOUSEHOLD, "Indaplovė", Decimal("2"), 30, False)
BOILER = Appliance(2, SECOND_HOUSEHOLD, "Boileris", Decimal("3"), 45, True)


def make_repository() -> HouseholdRepository:
    households = [
        Household(FIRST_HOUSEHOLD, "Pirmas", "two_zones", Decimal("0.01")),
        Household(SECOND_HOUSEHOLD, "Antras", "one_zone", Decimal("0.015")),
    ]
    return HouseholdRepository(households, [DISHWASHER, BOILER])


def test_household_sees_only_its_own_appliances():
    repository = make_repository()

    assert repository.list_appliances(FIRST_HOUSEHOLD) == [DISHWASHER]


def test_household_cannot_read_appliance_of_another_household():
    repository = make_repository()

    assert repository.find_appliance(FIRST_HOUSEHOLD, BOILER.id) is None


def test_household_cannot_change_appliance_of_another_household():
    repository = make_repository()
    takeover = Appliance(BOILER.id, FIRST_HOUSEHOLD, "Perimtas", Decimal("9"), 15, False)

    changed = repository.update_appliance(takeover)

    assert changed is False
    assert repository.find_appliance(SECOND_HOUSEHOLD, BOILER.id) == BOILER


def test_household_can_change_its_own_appliance():
    repository = make_repository()
    faster_dishwasher = Appliance(DISHWASHER.id, FIRST_HOUSEHOLD, "Indaplovė", Decimal("2"), 15, False)

    changed = repository.update_appliance(faster_dishwasher)

    assert changed is True
    assert repository.find_appliance(FIRST_HOUSEHOLD, DISHWASHER.id) == faster_dishwasher
