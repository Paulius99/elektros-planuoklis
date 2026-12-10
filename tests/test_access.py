from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.api import app, get_repository
from app.auth import create_token
from app.households import Appliance, Household, HouseholdRepository, User

FIRST_HOUSEHOLD = 1
SECOND_HOUSEHOLD = 2
FIRST_DISHWASHER = Appliance(1, FIRST_HOUSEHOLD, "Indaplovė", Decimal("2"), 30, False)
SECOND_DISHWASHER = Appliance(5, SECOND_HOUSEHOLD, "Indaplovė", Decimal("1.8"), 45, False)
FIRST_OWNER = User(FIRST_HOUSEHOLD, "owner")
FIRST_MEMBER = User(FIRST_HOUSEHOLD, "member")
SECOND_OWNER = User(SECOND_HOUSEHOLD, "owner")
FOUR_ZONES = {"tariff_plan": "four_zones", "margin": 0.01}
FOREIGN_PROFILE = {"name": "Perimta", "power_kw": 9, "duration_minutes": 15, "interruptible": False}

client = TestClient(app)


@pytest.fixture
def repository(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "testams-skirtas-ilgas-slaptas-raktas-123456")
    repository = HouseholdRepository(
        [
            Household(FIRST_HOUSEHOLD, "Sodų g. 5 namas", "two_zones", Decimal("0.01")),
            Household(SECOND_HOUSEHOLD, "Liepų g. 12 butas", "one_zone", Decimal("0.015")),
        ],
        [FIRST_DISHWASHER, SECOND_DISHWASHER],
    )
    app.dependency_overrides[get_repository] = lambda: repository
    yield repository
    app.dependency_overrides.clear()


def signed_in(user: User) -> dict:
    return {"Authorization": f"Bearer {create_token(user)}"}


def plan_dishwasher(user: User, appliance_id: int):
    window = {"appliance_id": appliance_id, "window_start": "2026-11-11T22:30", "window_end": "2026-11-11T23:30"}
    return client.post("/plan", json=[window], headers=signed_in(user))


def test_request_with_forged_token_is_rejected(repository):
    response = client.get("/appliances", headers={"Authorization": "Bearer suklastotas"})

    assert response.status_code == 401


def test_household_cannot_plan_appliance_of_another_household(repository):
    response = plan_dishwasher(FIRST_OWNER, SECOND_DISHWASHER.id)

    assert response.status_code == 404


def test_household_cannot_change_appliance_of_another_household(repository):
    response = client.put(f"/appliances/{SECOND_DISHWASHER.id}", json=FOREIGN_PROFILE, headers=signed_in(FIRST_OWNER))

    assert response.status_code == 404
    assert repository.find_appliance(SECOND_HOUSEHOLD, SECOND_DISHWASHER.id) == SECOND_DISHWASHER


def test_member_cannot_change_household_settings(repository):
    response = client.put("/household", json=FOUR_ZONES, headers=signed_in(FIRST_MEMBER))

    assert response.status_code == 403


def test_settings_change_only_plans_of_own_household(repository):
    client.put("/household", json=FOUR_ZONES, headers=signed_in(FIRST_OWNER))

    first_plan = plan_dishwasher(FIRST_OWNER, FIRST_DISHWASHER.id).json()["plans"][0]
    second_plan = plan_dishwasher(SECOND_OWNER, SECOND_DISHWASHER.id).json()["plans"][0]

    assert first_plan["cost_eur"] == 0.4146791
    assert second_plan["cost_eur"] == 0.64118142
