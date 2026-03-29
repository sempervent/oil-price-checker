from abc import ABC, abstractmethod

from app.providers.types import ProviderFetchResult


class BasePriceProvider(ABC):
    """Pluggable source adapter returning normalized domain objects."""

    code: str
    name: str
    base_url: str | None
    parser_version: str = "1.0.0"
    default_cadence_seconds: int = 3600

    @abstractmethod
    async def fetch(self) -> ProviderFetchResult:
        """Retrieve and parse remote data. Must be idempotent from caller perspective."""
