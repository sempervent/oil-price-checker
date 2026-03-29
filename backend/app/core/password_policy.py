"""Password strength rules by environment profile."""

import re

from app.core.config import AppEnvironment


def validate_password(password: str, environment: AppEnvironment) -> None:
    if environment == AppEnvironment.production:
        if len(password) < 12:
            msg = "Password must be at least 12 characters"
            raise ValueError(msg)
        if not re.search(r"[A-Z]", password):
            msg = "Password must include an uppercase letter"
            raise ValueError(msg)
        if not re.search(r"[a-z]", password):
            msg = "Password must include a lowercase letter"
            raise ValueError(msg)
        if not re.search(r"\d", password):
            msg = "Password must include a digit"
            raise ValueError(msg)
        if not re.search(r'[^A-Za-z0-9\s]', password):
            msg = "Password must include a symbol"
            raise ValueError(msg)
    elif environment == AppEnvironment.staging:
        if len(password) < 10:
            msg = "Password must be at least 10 characters"
            raise ValueError(msg)
    else:
        if len(password) < 8:
            msg = "Password must be at least 8 characters"
            raise ValueError(msg)
