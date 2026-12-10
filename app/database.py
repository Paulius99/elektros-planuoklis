import psycopg

from app.households import Appliance, Household, User


class PostgresHouseholdRepository:

    def __init__(self, database_url: str):
        self._database_url = database_url

    def find_household(self, household_id: int) -> Household | None:
        row = self._fetch_one(
            "SELECT id, name, tariff_plan, margin FROM households WHERE id = %s",
            (household_id,),
        )
        return Household(*row) if row else None

    def list_appliances(self, household_id: int) -> list[Appliance]:
        rows = self._fetch_all(
            "SELECT id, household_id, name, power_kw, duration_minutes, interruptible"
            " FROM appliances WHERE household_id = %s ORDER BY id",
            (household_id,),
        )
        return [Appliance(*row) for row in rows]

    def find_appliance(self, household_id: int, appliance_id: int) -> Appliance | None:
        row = self._fetch_one(
            "SELECT id, household_id, name, power_kw, duration_minutes, interruptible"
            " FROM appliances WHERE household_id = %s AND id = %s",
            (household_id, appliance_id),
        )
        return Appliance(*row) if row else None

    def update_appliance(self, changed: Appliance) -> bool:
        updated_rows = self._execute(
            "UPDATE appliances SET name = %s, power_kw = %s, duration_minutes = %s, interruptible = %s"
            " WHERE household_id = %s AND id = %s",
            (
                changed.name,
                changed.power_kw,
                changed.duration_minutes,
                changed.interruptible,
                changed.household_id,
                changed.id,
            ),
        )
        return updated_rows == 1

    def update_household(self, changed: Household) -> None:
        self._execute(
            "UPDATE households SET tariff_plan = %s, margin = %s WHERE id = %s",
            (changed.tariff_plan, changed.margin, changed.id),
        )

    def find_user(self, username: str, password: str) -> User | None:
        row = self._fetch_one(
            "SELECT household_id, role FROM users"
            " WHERE username = %s AND password_hash = crypt(%s, password_hash)",
            (username, password),
        )
        return User(*row) if row else None

    def _fetch_one(self, query: str, parameters: tuple) -> tuple | None:
        with psycopg.connect(self._database_url) as connection:
            return connection.execute(query, parameters).fetchone()

    def _fetch_all(self, query: str, parameters: tuple) -> list[tuple]:
        with psycopg.connect(self._database_url) as connection:
            return connection.execute(query, parameters).fetchall()

    def _execute(self, query: str, parameters: tuple) -> int:
        with psycopg.connect(self._database_url) as connection:
            return connection.execute(query, parameters).rowcount
