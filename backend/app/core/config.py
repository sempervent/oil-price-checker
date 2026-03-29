from __future__ import annotations

import json
from enum import Enum
from functools import lru_cache
from typing import Any

from pydantic import Field, computed_field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnvironment(str, Enum):
    dev = "dev"
    test = "test"
    staging = "staging"
    production = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: AppEnvironment = Field(default=AppEnvironment.dev, alias="ENVIRONMENT")

    app_name: str = "oil-price-tracker"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # OpenAPI UI + schema (disable on public internet: set EXPOSE_OPENAPI=false)
    expose_openapi: bool = Field(default=True, alias="EXPOSE_OPENAPI")

    database_pool_size: int = Field(default=5, ge=1, le=64, alias="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=10, ge=0, le=128, alias="DATABASE_MAX_OVERFLOW")

    secret_key: str = Field(default="change-me-in-production-use-openssl-rand-hex-32")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14

    # JWT jti denylist (logout / revocation); requires Redis in non-test envs.
    token_denylist_enabled: bool = True

    postgres_user: str = "opt"
    postgres_password: str = "opt"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "oil_tracker"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def database_url_sync(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    redis_url: str = Field(default="redis://localhost:6379/0")

    celery_broker_url: str = Field(default="redis://localhost:6379/0")
    celery_result_backend: str = Field(default="redis://localhost:6379/1")

    eia_api_key: str | None = None
    eia_base_url: str = "https://api.eia.gov/v2"

    opec_basket_url: str = "https://www.opec.org/basket/basketDayArchives.xml"

    aaa_gas_prices_url: str = "https://gasprices.aaa.com/"
    aaa_request_delay_seconds: float = 2.0
    aaa_user_agent: str = (
        "oil-price-tracker/0.1 (+https://example.local; compliance: see docs/providers.md)"
    )
    aaa_ingestion_enabled: bool = True

    seed_admin_email: str = "admin@example.com"
    seed_admin_password: str = "ChangeMeAdmin!123"
    allow_insecure_seed_credentials: bool = False

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    smtp_host: str | None = None
    smtp_port: int = 1025
    smtp_from: str = "noreply@oil-tracker.local"

    log_format: str = Field(default="text", description="text | json")
    expose_metrics: bool = Field(default=True)
    metrics_path: str = "/internal/metrics"

    readiness_check_migrations: bool = Field(default=False)

    login_max_attempts: int = 8
    login_lockout_minutes: int = 30
    circuit_breaker_failures: int = 5
    circuit_breaker_cooldown_minutes: int = 120

    # Session: httpOnly refresh cookie + in-memory access token (see docs/session-auth-architecture.md)
    auth_refresh_cookie_enabled: bool = Field(default=True, alias="AUTH_REFRESH_COOKIE_ENABLED")
    auth_cookie_secure: bool = Field(default=False, alias="AUTH_COOKIE_SECURE")
    auth_cookie_samesite: str = Field(default="lax", alias="AUTH_COOKIE_SAMESITE")
    auth_csrf_enabled: bool = Field(default=True, alias="AUTH_CSRF_ENABLED")

    # Empty or memory:// = in-process SlowAPI storage (not multi-instance safe).
    slowapi_storage_uri: str = Field(default="", alias="SLOWAPI_STORAGE_URI")

    # Cap stored raw payloads (replay / forensics); providers truncate to this byte budget (UTF-8).
    max_raw_payload_bytes: int = Field(default=350_000, alias="MAX_RAW_PAYLOAD_BYTES")

    # Auto-disable provider after repeated parse/schema drift failures.
    schema_quarantine_threshold: int = Field(default=3, alias="SCHEMA_QUARANTINE_THRESHOLD")

    # Skip duplicate Celery ingest for same provider within this window (seconds).
    celery_ingest_dedup_ttl_seconds: int = Field(default=300, alias="CELERY_INGEST_DEDUP_TTL_SECONDS")

    # Data quality (sanity / cross-source); findings are non-destructive flags for operators.
    data_quality_max_gas_price_per_gallon: float = Field(
        default=25.0, alias="DATA_QUALITY_MAX_GAS_PRICE_PER_GALLON"
    )
    data_quality_cross_source_max_diff_per_gallon: float = Field(
        default=0.5, alias="DATA_QUALITY_CROSS_SOURCE_MAX_DIFF_PER_GALLON"
    )
    data_quality_gas_spike_pct: float = Field(default=50.0, alias="DATA_QUALITY_GAS_SPIKE_PCT")
    data_quality_gas_spike_max_hours_apart: int = Field(
        default=72, alias="DATA_QUALITY_GAS_SPIKE_MAX_HOURS_APART"
    )

    # If set, requests with this header value skip rate limits (dev only; forbidden in production).
    rate_limit_bypass_header_name: str = Field(default="", alias="RATE_LIMIT_BYPASS_HEADER_NAME")
    rate_limit_bypass_secret: str = Field(default="", alias="RATE_LIMIT_BYPASS_SECRET")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Any) -> Any:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return [s.strip() for s in v.split(",") if s.strip()]
        return v

    @model_validator(mode="after")
    def production_safety(self) -> Settings:
        if self.environment == AppEnvironment.production:
            if len(self.secret_key) < 32:
                msg = "SECRET_KEY must be at least 32 characters in production"
                raise ValueError(msg)
            weak_secrets = {
                "change-me-in-production-use-openssl-rand-hex-32",
                "dev-secret-change-me",
            }
            if self.secret_key in weak_secrets:
                msg = "SECRET_KEY must not use a known weak default in production"
                raise ValueError(msg)
            if (
                self.seed_admin_password == "ChangeMeAdmin!123"
                and not self.allow_insecure_seed_credentials
            ):
                msg = (
                    "SEED_ADMIN_PASSWORD must be changed in production or set "
                    "ALLOW_INSECURE_SEED_CREDENTIALS=true (explicit escape hatch only)"
                )
                raise ValueError(msg)
            if self.rate_limit_bypass_secret:
                raise ValueError("RATE_LIMIT_BYPASS is not allowed in production")
        return self

    @model_validator(mode="after")
    def rc_test_overrides(self) -> Settings:
        if self.environment == AppEnvironment.test:
            return self.model_copy(
                update={
                    "auth_refresh_cookie_enabled": False,
                    "auth_csrf_enabled": False,
                    "slowapi_storage_uri": "memory://",
                }
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


def clear_settings_cache() -> None:
    get_settings.cache_clear()
