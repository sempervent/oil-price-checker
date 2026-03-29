import pytest

from app.core.config import AppEnvironment
from app.core.password_policy import validate_password


def test_dev_allows_eight_chars() -> None:
    validate_password("abcdefgh", AppEnvironment.dev)


def test_production_rejects_short() -> None:
    with pytest.raises(ValueError, match="12"):
        validate_password("Abcdef1!", AppEnvironment.production)


def test_production_requires_symbol() -> None:
    with pytest.raises(ValueError, match="symbol"):
        validate_password("Abcdefghij1", AppEnvironment.production)
