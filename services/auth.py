"""Doctor accounts with bcrypt-hashed passwords. No default account exists."""

import bcrypt
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.engine import Engine

from db.repository import add_user, get_password_hash

MIN_PASSWORD_LENGTH = 12
# bcrypt only reads the first 72 bytes; longer passwords are refused, not truncated.
MAX_PASSWORD_BYTES = 72

# Compared against when the username is unknown, so both paths cost one bcrypt check.
_DUMMY_HASH = bcrypt.hashpw(b"unused-placeholder", bcrypt.gensalt()).decode()


class NewUser(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9._-]{3,40}$")
    password: str

    @field_validator("password")
    @classmethod
    def _password_strength(cls, value: str) -> str:
        if len(value) < MIN_PASSWORD_LENGTH:
            raise ValueError(f"at least {MIN_PASSWORD_LENGTH} characters required")
        if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
            raise ValueError(f"at most {MAX_PASSWORD_BYTES} bytes allowed")
        return value


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode()


def create_user(engine: Engine, username: str, password: str) -> None:
    """Validate and store a doctor account. Raises on weak input or duplicates."""

    user = NewUser(username=username, password=password)
    add_user(engine, user.username, hash_password(user.password))


def authenticate(engine: Engine, username: str, password: str) -> bool:
    encoded = (password or "").encode("utf-8")
    if not username or not encoded or len(encoded) > MAX_PASSWORD_BYTES:
        return False
    stored = get_password_hash(engine, username.strip())
    matched = bcrypt.checkpw(encoded, (stored or _DUMMY_HASH).encode())
    return stored is not None and matched
