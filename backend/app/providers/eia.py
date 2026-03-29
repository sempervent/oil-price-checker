"""EIA official API adapter (priority 1 for U.S. oil and fuel where published).

Requires ``EIA_API_KEY`` (see https://www.eia.gov/opendata/). Without a key,
benchmark and retail fetches are skipped with a note in ``parser_notes``.
"""

from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from typing import Any

import httpx

from app.core.config import get_settings
from app.models.enums import BenchmarkCode, FuelGradeCode
from app.providers.base import BasePriceProvider
from app.providers.http_client import build_client
from app.providers.types import BenchmarkPoint, ProviderFetchResult, StateFuelPoint

logger = logging.getLogger(__name__)

_EIA_PRODUCT_TO_BENCHMARK: dict[str, BenchmarkCode] = {
    "EPCWTI": BenchmarkCode.wti,
    "EPCBRENT": BenchmarkCode.brent,
}

# Retail gasoline/diesel product codes (EIA PSM / GND — verify in EIA Open Data docs).
_EIA_RETAIL_PRODUCT_TO_GRADE: dict[str, FuelGradeCode] = {
    "EPM0": FuelGradeCode.regular,
    "EPM1": FuelGradeCode.midgrade,
    "EPM2": FuelGradeCode.premium,
    "EPD": FuelGradeCode.diesel,
    "ETH85": FuelGradeCode.e85,
}


class EIAProvider(BasePriceProvider):
    code = "eia"
    name = "U.S. Energy Information Administration"
    base_url = "https://api.eia.gov/v2"
    default_cadence_seconds = 6 * 3600

    async def fetch(self) -> ProviderFetchResult:
        settings = get_settings()
        raw: dict[str, Any] = {"benchmarks": [], "retail": []}
        notes: list[str] = []
        benchmarks: list[BenchmarkPoint] = []
        state_fuels: list[StateFuelPoint] = []

        if not settings.eia_api_key:
            notes.append("EIA_API_KEY not set; skipping EIA fetches.")
            return ProviderFetchResult(
                benchmarks=[],
                state_fuels=[],
                raw_payload=raw,
                parser_notes="; ".join(notes),
            )

        async with build_client(timeout=120.0) as client:
            for product, bench in _EIA_PRODUCT_TO_BENCHMARK.items():
                try:
                    rows, snap = await self._fetch_spot_series(client, settings.eia_api_key, product)
                    raw["benchmarks"].append(snap)
                    for row in rows:
                        benchmarks.append(row)
                except Exception as exc:  # noqa: BLE001
                    logger.exception("EIA spot fetch failed for %s", product)
                    notes.append(f"spot {product}: {exc}")

            try:
                retail_rows, retail_snap = await self._fetch_retail_state_series(
                    client, settings.eia_api_key
                )
                raw["retail"] = retail_snap
                state_fuels.extend(retail_rows)
            except Exception as exc:  # noqa: BLE001
                logger.exception("EIA retail fetch failed")
                notes.append(f"retail: {exc}")

        return ProviderFetchResult(
            benchmarks=benchmarks,
            state_fuels=state_fuels,
            raw_payload=raw,
            parser_notes="; ".join(notes) if notes else None,
        )

    async def _fetch_spot_series(
        self, client: httpx.AsyncClient, api_key: str, product: str
    ) -> tuple[list[BenchmarkPoint], dict[str, Any]]:
        url = f"{self.base_url}/petroleum/pri/spt/data/"
        params: list[tuple[str, str]] = [
            ("api_key", api_key),
            ("frequency", "daily"),
            ("data[0]", "value"),
            ("facets[product][]", product),
            ("sort[0][column]", "period"),
            ("sort[0][direction]", "desc"),
            ("length", "500"),
        ]
        r = await client.get(url, params=params)
        r.raise_for_status()
        body = r.json()
        out = _benchmark_rows_from_response_body(body, product)
        return out, {"product": product, "response": body}

    async def _fetch_retail_state_series(
        self, client: httpx.AsyncClient, api_key: str
    ) -> tuple[list[StateFuelPoint], Any]:
        """Weekly retail gasoline/diesel by U.S. state where EIA publishes duoarea state codes."""

        url = f"{self.base_url}/petroleum/pri/gnd/data/"
        params: list[tuple[str, str]] = [
            ("api_key", api_key),
            ("frequency", "weekly"),
            ("data[0]", "value"),
            ("sort[0][column]", "period"),
            ("sort[0][direction]", "desc"),
            ("length", "5000"),
        ]
        for code in _EIA_RETAIL_PRODUCT_TO_GRADE:
            params.append(("facets[product][]", code))

        r = await client.get(url, params=params)
        r.raise_for_status()
        body = r.json()
        out = _retail_rows_from_response_body(body)
        return out, {"response": body}


def _normalize_state_area(area: str) -> str | None:
    """Map EIA duoarea / area label to two-letter postal code when possible."""
    a = area.upper().strip()
    if len(a) == 2 and a.isalpha():
        return a
    # Some rows use names — minimal map for common patterns (extend via DB lookup in production).
    if "CALIFORNIA" in a:
        return "CA"
    if "TEXAS" in a:
        return "TX"
    return None


def _benchmark_rows_from_response_body(body: dict[str, Any], product: str) -> list[BenchmarkPoint]:
    data = body.get("response", {}).get("data", [])
    bench = _EIA_PRODUCT_TO_BENCHMARK.get(product)
    if bench is None:
        return []
    out: list[BenchmarkPoint] = []
    for row in data:
        period = row.get("period")
        val = row.get("value")
        if period is None or val is None:
            continue
        try:
            d = date.fromisoformat(str(period))
            price = Decimal(str(val))
        except (ValueError, ArithmeticError):
            continue
        out.append(
            BenchmarkPoint(
                benchmark=bench,
                observation_date=d,
                price_usd_per_bbl=price,
                confidence_notes="EIA petroleum/pri/spt daily",
            )
        )
    return out


def _retail_rows_from_response_body(body: dict[str, Any]) -> list[StateFuelPoint]:
    data = body.get("response", {}).get("data", [])
    out: list[StateFuelPoint] = []
    for row in data:
        area = str(row.get("duoarea") or row.get("area-name") or "").strip()
        product = str(row.get("product") or "").strip()
        period = row.get("period")
        val = row.get("value")
        grade = _EIA_RETAIL_PRODUCT_TO_GRADE.get(product)
        if not grade or not period or val is None:
            continue
        postal = _normalize_state_area(area)
        if not postal:
            continue
        try:
            d = date.fromisoformat(str(period))
            price = Decimal(str(val))
        except (ValueError, ArithmeticError):
            continue
        out.append(
            StateFuelPoint(
                state_postal=postal,
                grade=grade,
                price_date=d,
                price_per_gallon=price,
                confidence_notes="EIA petroleum/pri/gnd weekly",
            )
        )
    return out


def parse_stored_payload(raw: dict[str, Any]) -> ProviderFetchResult:
    """Re-parse a stored raw payload (replay / forensics)."""
    benchmarks: list[BenchmarkPoint] = []
    state_fuels: list[StateFuelPoint] = []
    notes: list[str] = []
    for item in raw.get("benchmarks") or []:
        if not isinstance(item, dict):
            continue
        product = item.get("product")
        body = item.get("response")
        if not product or not isinstance(body, dict):
            notes.append("benchmark entry missing product or response body")
            continue
        benchmarks.extend(_benchmark_rows_from_response_body(body, str(product)))
    retail = raw.get("retail")
    if isinstance(retail, dict):
        body = retail.get("response")
        if isinstance(body, dict):
            state_fuels.extend(_retail_rows_from_response_body(body))
        else:
            notes.append("retail.response missing or not an object (legacy payload shape)")
    return ProviderFetchResult(
        benchmarks=benchmarks,
        state_fuels=state_fuels,
        raw_payload=raw,
        parser_notes="; ".join(notes) if notes else None,
    )
