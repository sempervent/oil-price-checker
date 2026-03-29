import os

# Ensure settings + limiter see test profile before any `app` import during collection.
os.environ["ENVIRONMENT"] = "test"

import pytest

from app.core.config import clear_settings_cache


@pytest.fixture(autouse=True)
def _test_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "test")
    clear_settings_cache()
    yield
    clear_settings_cache()
