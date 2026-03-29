import enum


class UserRole(str, enum.Enum):
    admin = "admin"
    user = "user"


class AccountApprovalStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class BenchmarkCode(str, enum.Enum):
    wti = "WTI"
    brent = "BRENT"
    opec_basket = "OPEC_BASKET"


class FuelGradeCode(str, enum.Enum):
    regular = "REGULAR"
    midgrade = "MIDGRADE"
    premium = "PREMIUM"
    diesel = "DIESEL"
    e85 = "E85"


class IngestionRunStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    success = "success"
    partial = "partial"
    failed = "failed"


class AlertRuleType(str, enum.Enum):
    threshold_state_price = "threshold_state_price"
    pct_change_dod = "pct_change_dod"
    source_stale = "source_stale"
    cross_source_divergence = "cross_source_divergence"
    benchmark_spike = "benchmark_spike"
    anomaly_zscore = "anomaly_zscore"
    scheduled_comparison = "scheduled_comparison"


class AlertEventSeverity(str, enum.Enum):
    info = "info"
    warning = "warning"
    critical = "critical"
