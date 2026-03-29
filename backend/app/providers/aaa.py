"""AAA public gas price pages (fallback / supplemental, priority 4).

**Compliance:** This module performs HTTP GETs against AAA's public marketing site
(``gasprices.aaa.com``). Before production use, review AAA's robots.txt, terms of use,
and rate limits. The implementation is isolated, uses a descriptive User-Agent,
honors ``AAA_REQUEST_DELAY_SECONDS``, and should be disabled if AAA objects.

**Brittleness:** Page structure is not a stable API. Selectors may break; ingestion
records ``parser_notes`` and raw HTML snippets in tests use fixtures only.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from bs4 import BeautifulSoup

from app.core.config import get_settings
from app.models.enums import FuelGradeCode
from app.providers.base import BasePriceProvider
from app.providers.http_client import build_client
from app.providers.types import ProviderFetchResult, StateFuelPoint

logger = logging.getLogger(__name__)

# Patterns for embedded JSON blobs (defensive; site-specific).
_JSON_LD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(?P<body>.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)


class AAAProvider(BasePriceProvider):
    code = "aaa"
    name = "AAA Gas Prices (public pages)"
    parser_version = "1.0.0"
    default_cadence_seconds = 12 * 3600

    def __init__(self) -> None:
        s = get_settings()
        self.base_url = str(s.aaa_gas_prices_url)
        self._delay = float(s.aaa_request_delay_seconds)
        self._ua = s.aaa_user_agent

    async def fetch(self) -> ProviderFetchResult:
        headers = {"User-Agent": self._ua, "Accept": "text/html,application/json"}
        raw: dict[str, Any] = {"url": self.base_url, "parsed": []}
        notes: list[str] = []
        state_fuels: list[StateFuelPoint] = []

        try:
            async with build_client(timeout=90.0) as client:
                client.headers.update(headers)
                await asyncio.sleep(self._delay)
                r = await client.get(self.base_url)
                r.raise_for_status()
                html = r.text
                raw["html_length"] = len(html)
                max_b = get_settings().max_raw_payload_bytes
                raw["html_text"] = html.encode("utf-8")[:max_b].decode("utf-8", errors="ignore")
                state_fuels.extend(_parse_aaa_html(html, raw))
                if not state_fuels:
                    notes.append(
                        "AAA HTML contained no recognizable state price rows; "
                        "selectors may need updating."
                    )
        except Exception as exc:  # noqa: BLE001
            logger.exception("AAA fetch failed")
            notes.append(str(exc))

        return ProviderFetchResult(
            benchmarks=[],
            state_fuels=state_fuels,
            raw_payload=raw,
            parser_notes="; ".join(notes) if notes else None,
        )


def parse_stored_payload(raw: dict[str, Any]) -> ProviderFetchResult:
    html = raw.get("html_text")
    if not isinstance(html, str) or not html.strip():
        return ProviderFetchResult(
            benchmarks=[],
            state_fuels=[],
            raw_payload=raw,
            parser_notes="missing or empty html_text (legacy payload cannot be replayed)",
        )
    parsed_meta: dict[str, Any] = {"url": raw.get("url"), "parsed": []}
    state_fuels = _parse_aaa_html(html, parsed_meta)
    notes: list[str] = []
    if not state_fuels:
        notes.append(
            "AAA HTML contained no recognizable state price rows; selectors may need updating."
        )
    return ProviderFetchResult(
        benchmarks=[],
        state_fuels=state_fuels,
        raw_payload={**raw, "parsed": parsed_meta.get("parsed", [])},
        parser_notes="; ".join(notes) if notes else None,
    )


def _parse_aaa_html(html: str, raw: dict[str, Any]) -> list[StateFuelPoint]:
    out: list[StateFuelPoint] = []
    soup = BeautifulSoup(html, "lxml")

    for script in soup.find_all("script"):
        if not script.string:
            continue
        text = script.string.strip()
        if "state" in text.lower() and ("average" in text.lower() or "price" in text.lower()):
            blob = _try_json_extract(text)
            if blob:
                raw["parsed"].append({"kind": "inline_script_json", "keys": list(blob)[:20]})
                out.extend(_state_prices_from_json_blob(blob))

    for m in _JSON_LD_RE.finditer(html):
        blob = _try_json_extract(m.group("body"))
        if blob:
            out.extend(_state_prices_from_json_blob(blob))

    # Table fallback: rows with state name + currency
    for row in soup.select("tr"):
        cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
        if len(cells) < 2:
            continue
        postal = _guess_postal_from_label(cells[0])
        price = _parse_price_cell(cells[1])
        if postal and price is not None:
            out.append(
                StateFuelPoint(
                    state_postal=postal,
                    grade=FuelGradeCode.regular,
                    price_date=date.today(),
                    price_per_gallon=price,
                    confidence_notes="AAA HTML table heuristic",
                )
            )

    return out


def _try_json_extract(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None
    return None


def _state_prices_from_json_blob(blob: Any) -> list[StateFuelPoint]:
    out: list[StateFuelPoint] = []
    stack: list[Any] = [blob]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            for k, v in cur.items():
                if k.lower() in {"states", "stateprices", "data", "items"} and isinstance(
                    v, list
                ):
                    for item in v:
                        pt = _point_from_state_dict(item)
                        if pt:
                            out.append(pt)
                stack.append(v)
        elif isinstance(cur, list):
            stack.extend(cur)
    return out


def _point_from_state_dict(obj: Any) -> StateFuelPoint | None:
    if not isinstance(obj, dict):
        return None
    keys = {k.lower(): k for k in obj}
    abbr_k = keys.get("abbreviation") or keys.get("state") or keys.get("code")
    price_k = keys.get("average") or keys.get("regular") or keys.get("price")
    if not abbr_k or not price_k:
        return None
    abbr = str(obj[abbr_k]).strip().upper()
    if len(abbr) != 2 or not abbr.isalpha():
        return None
    price = _parse_price_cell(str(obj[price_k]))
    if price is None:
        return None
    return StateFuelPoint(
        state_postal=abbr,
        grade=FuelGradeCode.regular,
        price_date=date.today(),
        price_per_gallon=price,
        published_at=datetime.now(tz=UTC),
        confidence_notes="AAA embedded JSON heuristic",
    )


def _parse_price_cell(text: str) -> Decimal | None:
    m = re.search(r"\d+\.\d{2,3}", text.replace(",", ""))
    if not m:
        return None
    try:
        return Decimal(m.group(0))
    except ArithmeticError:
        return None


def _guess_postal_from_label(label: str) -> str | None:
    """Very small map for table fallback demos; real data should use JSON/API paths."""
    u = label.strip().upper()
    if len(u) == 2 and u.isalpha():
        return u
    return None
