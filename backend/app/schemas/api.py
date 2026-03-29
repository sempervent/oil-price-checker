from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import (
    AccountApprovalStatus,
    AlertEventSeverity,
    AlertRuleType,
    BenchmarkCode,
    FuelGradeCode,
    IngestionRunStatus,
    UserRole,
)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    refresh_token: str | None = Field(default=None, max_length=512)


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(default=None, max_length=512)


class UserPublic(BaseModel):
    id: int
    email: str
    full_name: str | None
    role: UserRole
    approval_status: AccountApprovalStatus

    model_config = {"from_attributes": True}


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class BenchmarkCurrent(BaseModel):
    benchmark: BenchmarkCode
    price_usd_per_bbl: Decimal
    observation_date: date
    source_code: str
    fetched_at: datetime | None


class StatePriceCurrent(BaseModel):
    state_postal: str
    state_name: str
    fuel_grade: FuelGradeCode
    price_per_gallon: Decimal
    price_date: date
    source_code: str
    canonical_selection_note: str | None = None


class Mover(BaseModel):
    state_postal: str
    state_name: str
    fuel_grade: FuelGradeCode
    change_abs: Decimal
    change_pct: Decimal | None
    window: str


class ProviderStatus(BaseModel):
    code: str
    name: str
    is_enabled: bool
    last_successful_fetch_at: datetime | None
    last_error: str | None
    expected_freshness_hours: float
    fetch_cadence_seconds: int
    consecutive_failures: int = 0
    circuit_open_until: datetime | None = None
    schema_drift_failures: int = 0
    auto_disabled_at: datetime | None = None
    auto_disabled_reason: str | None = None

    model_config = {"from_attributes": True}


class ProviderPatch(BaseModel):
    is_enabled: bool | None = None


class IngestionRunPublic(BaseModel):
    id: int
    provider_code: str
    status: IngestionRunStatus
    started_at: datetime
    completed_at: datetime | None
    records_ingested: int
    error_message: str | None

    model_config = {"from_attributes": True}


class AlertRuleCreate(BaseModel):
    name: str
    rule_type: AlertRuleType
    config: dict[str, Any]
    is_enabled: bool = True


class AlertRulePublic(BaseModel):
    id: int
    name: str
    rule_type: AlertRuleType
    config: dict[str, Any]
    is_enabled: bool

    model_config = {"from_attributes": True}


class AlertEventPublic(BaseModel):
    id: int
    alert_rule_id: int
    triggered_at: datetime
    severity: AlertEventSeverity
    message: str
    context: dict[str, Any] | None
    dedup_key: str | None = None
    acknowledged_at: datetime | None = None
    acknowledged_by_user_id: int | None = None

    model_config = {"from_attributes": True}


class DataQualityFindingPublic(BaseModel):
    id: int
    finding_type: str
    severity: str
    summary: str
    detail: str | None
    context: dict[str, Any] | None
    dedup_fingerprint: str
    created_at: datetime
    cleared_at: datetime | None
    acknowledged_at: datetime | None
    source_provider_id: int | None

    model_config = {"from_attributes": True}


class Paginated(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
