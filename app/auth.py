from datetime import datetime, timedelta, timezone
from os import environ

import jwt

from app.households import User

OWNER = "owner"
TOKEN_LIFETIME = timedelta(hours=8)
SIGNING_ALGORITHM = "HS256"


def create_token(user: User) -> str:
    claims = {
        "household_id": user.household_id,
        "role": user.role,
        "exp": datetime.now(timezone.utc) + TOKEN_LIFETIME,
    }
    return jwt.encode(claims, environ["JWT_SECRET"], algorithm=SIGNING_ALGORITHM)


def read_token(token: str) -> User | None:
    try:
        claims = jwt.decode(token, environ["JWT_SECRET"], algorithms=[SIGNING_ALGORITHM])
    except jwt.InvalidTokenError:
        return None
    return User(claims["household_id"], claims["role"])
