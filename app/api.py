import json
from datetime import datetime
from decimal import Decimal
from os import environ
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.database import PostgresHouseholdRepository
from app.households import Appliance, Household, HouseholdRepository
from app.intervals import LOCAL_TIME_ZONE
from app.models import ApplianceRequest, Plan
from app.planner import Planner
from app.prices import FilePriceProvider
from app.tariffs import create_tariff

PROJECT_DIR = Path(__file__).parent.parent
TARIFF_CONFIG = json.loads((PROJECT_DIR / "config" / "tariffs.json").read_text(encoding="utf-8"))
NOT_FOUND = 404

Repository = PostgresHouseholdRepository | HouseholdRepository

app = FastAPI(title="Elektros prietaisų įjungimo planuoklis")
price_provider = FilePriceProvider(PROJECT_DIR / "data" / "exchange_prices.json")


class ApplianceProfile(BaseModel):
    name: str
    power_kw: Decimal = Field(gt=0)
    duration_minutes: int = Field(gt=0)
    interruptible: bool


class PlanItem(BaseModel):
    appliance_id: int
    window_start: datetime
    window_end: datetime


def get_repository() -> Repository:
    return PostgresHouseholdRepository(environ["DATABASE_URL"])


def current_household(
    x_household_id: int = Header(),
    repository: Repository = Depends(get_repository),
) -> Household:
    household = repository.find_household(x_household_id)
    if household is None:
        raise HTTPException(status_code=NOT_FOUND, detail="Namų ūkis nerastas")
    return household


@app.get("/")
def show_page():
    return FileResponse(PROJECT_DIR / "web" / "index.html")


@app.get("/appliances")
def list_appliances(
    household: Household = Depends(current_household),
    repository: Repository = Depends(get_repository),
):
    return [_appliance_json(appliance) for appliance in repository.list_appliances(household.id)]


@app.put("/appliances/{appliance_id}")
def update_appliance(
    appliance_id: int,
    profile: ApplianceProfile,
    household: Household = Depends(current_household),
    repository: Repository = Depends(get_repository),
):
    changed = Appliance(
        appliance_id,
        household.id,
        profile.name,
        profile.power_kw,
        profile.duration_minutes,
        profile.interruptible,
    )
    if not repository.update_appliance(changed):
        raise HTTPException(status_code=NOT_FOUND, detail="Prietaisas nerastas")
    return _appliance_json(changed)


@app.post("/plan")
def create_plan(
    items: list[PlanItem],
    household: Household = Depends(current_household),
    repository: Repository = Depends(get_repository),
):
    requests = [_to_request(item, household, repository) for item in items]
    tariff = create_tariff(household.tariff_plan, household.margin, TARIFF_CONFIG)
    plan = Planner(tariff, price_provider.exchange_prices()).plan(requests)
    return _plan_json(plan)


def _to_request(item: PlanItem, household: Household, repository: Repository) -> ApplianceRequest:
    appliance = repository.find_appliance(household.id, item.appliance_id)
    if appliance is None:
        raise HTTPException(status_code=NOT_FOUND, detail="Prietaisas nerastas")
    return ApplianceRequest(
        appliance.name,
        appliance.power_kw,
        appliance.duration_minutes,
        appliance.interruptible,
        _with_local_zone(item.window_start),
        _with_local_zone(item.window_end),
    )


def _with_local_zone(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=LOCAL_TIME_ZONE)
    return moment


def _appliance_json(appliance: Appliance) -> dict:
    return {
        "id": appliance.id,
        "name": appliance.name,
        "power_kw": float(appliance.power_kw),
        "duration_minutes": appliance.duration_minutes,
        "interruptible": appliance.interruptible,
    }


def _plan_json(plan: Plan) -> dict:
    return {
        "plans": [
            {
                "appliance": appliance_plan.appliance,
                "start_times": [_local_time(start) for start in appliance_plan.start_times],
                "cost_eur": float(appliance_plan.cost),
                "savings_eur": float(appliance_plan.savings),
                "explanation": appliance_plan.explanation,
            }
            for appliance_plan in plan.appliance_plans
        ],
        "errors": [
            {"appliance": error.appliance, "message": error.message}
            for error in plan.errors
        ],
    }


def _local_time(moment: datetime) -> str:
    return moment.astimezone(LOCAL_TIME_ZONE).isoformat(timespec="minutes")
