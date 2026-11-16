import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True)
class Household:
    id: int
    name: str
    tariff_plan: str
    margin: Decimal


@dataclass(frozen=True)
class Appliance:
    id: int
    household_id: int
    name: str
    power_kw: Decimal
    duration_minutes: int
    interruptible: bool


class HouseholdRepository:

    def __init__(self, households: list[Household], appliances: list[Appliance]):
        self._households = households
        self._appliances = appliances

    def find_household(self, household_id: int) -> Household | None:
        for household in self._households:
            if household.id == household_id:
                return household
        return None

    def list_appliances(self, household_id: int) -> list[Appliance]:
        return [appliance for appliance in self._appliances if appliance.household_id == household_id]

    def find_appliance(self, household_id: int, appliance_id: int) -> Appliance | None:
        for appliance in self.list_appliances(household_id):
            if appliance.id == appliance_id:
                return appliance
        return None

    def update_appliance(self, changed: Appliance) -> bool:
        current = self.find_appliance(changed.household_id, changed.id)
        if current is None:
            return False
        self._appliances[self._appliances.index(current)] = changed
        return True


def load_repository(path: Path) -> HouseholdRepository:
    saved = json.loads(path.read_text(encoding="utf-8"))
    households = [_to_household(row) for row in saved["households"]]
    appliances = [_to_appliance(row) for row in saved["appliances"]]
    return HouseholdRepository(households, appliances)


def _to_household(row: dict) -> Household:
    return Household(row["id"], row["name"], row["tariff_plan"], Decimal(row["margin"]))


def _to_appliance(row: dict) -> Appliance:
    return Appliance(
        row["id"],
        row["household_id"],
        row["name"],
        Decimal(row["power_kw"]),
        row["duration_minutes"],
        row["interruptible"],
    )
