import pytest
from pydantic import ValidationError

from app.core.config import Settings, clear_settings_cache


def test_production_requires_long_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "x" * 20)
    clear_settings_cache()
    with pytest.raises(ValidationError):
        Settings()
    clear_settings_cache()


def test_production_rejects_default_admin_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "a" * 40)
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", "ChangeMeAdmin!123")
    clear_settings_cache()
    with pytest.raises(ValidationError):
        Settings()
    clear_settings_cache()


def test_production_expose_openapi_can_be_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "a" * 40)
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", "UniqueProdAdmin!9chars")
    monkeypatch.setenv("EXPOSE_OPENAPI", "false")
    clear_settings_cache()
    s = Settings()
    assert s.expose_openapi is False
    clear_settings_cache()


def test_production_accepts_custom_admin_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "a" * 40)
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", "UniqueProdAdmin!9chars")
    clear_settings_cache()
    s = Settings()
    assert s.seed_admin_password == "UniqueProdAdmin!9chars"
    clear_settings_cache()
