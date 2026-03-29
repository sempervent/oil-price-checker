from app.core.config import Settings, clear_settings_cache


def test_cors_json_env(monkeypatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", '["http://a.test","http://b.test"]')
    clear_settings_cache()
    s = Settings()
    assert s.cors_origins == ["http://a.test", "http://b.test"]
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    clear_settings_cache()
