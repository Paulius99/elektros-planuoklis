from dataclasses import dataclass
from decimal import Decimal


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


@dataclass(frozen=True)
class User:
    household_id: int
    role: str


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

    def update_household(self, changed: Household) -> None:
        current = self.find_household(changed.id)
        self._households[self._households.index(current)] = changed
