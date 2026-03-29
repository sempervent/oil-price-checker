from app.providers.aaa import AAAProvider
from app.providers.base import BasePriceProvider
from app.providers.eia import EIAProvider
from app.providers.opec import OPECProvider

PROVIDER_REGISTRY: dict[str, type[BasePriceProvider]] = {
    "eia": EIAProvider,
    "opec": OPECProvider,
    "aaa": AAAProvider,
}


def get_provider_instance(code: str) -> BasePriceProvider:
    cls = PROVIDER_REGISTRY.get(code)
    if cls is None:
        msg = f"Unknown provider code: {code}"
        raise KeyError(msg)
    return cls()
