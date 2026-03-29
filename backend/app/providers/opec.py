"""OPEC Reference Basket official source (priority 2).

Parses published basket archive XML when available. OPEC may change URLs or formats;
failures are recorded on the provider and in ``parser_notes`` without crashing ingestion.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.core.config import get_settings
from app.models.enums import BenchmarkCode
from app.providers.base import BasePriceProvider
from app.providers.http_client import get_text
from app.providers.types import BenchmarkPoint, ProviderFetchResult

logger = logging.getLogger(__name__)


class OPECProvider(BasePriceProvider):
    code = "opec"
    name = "OPEC Reference Basket"
    parser_version = "1.1.0"
    default_cadence_seconds = 24 * 3600

    def __init__(self) -> None:
        self.base_url = str(get_settings().opec_basket_url)

    async def fetch(self) -> ProviderFetchResult:
        raw: dict[str, Any] = {"url": self.base_url, "entries": []}
        benchmarks: list[BenchmarkPoint] = []
        notes: list[str] = []

        try:
            text, ctype = await get_text(self.base_url)
            raw["content_type"] = ctype
            raw["length"] = len(text)
            max_b = get_settings().max_raw_payload_bytes
            raw["xml_text"] = text.encode("utf-8")[:max_b].decode("utf-8", errors="ignore")
            entries, points = _parse_basket_xml(text)
            raw["entries"] = entries[:50]
            benchmarks.extend(points)
            if not points:
                notes.append("OPEC XML contained no parsable basket rows (format may have changed).")
        except Exception as exc:  # noqa: BLE001
            logger.exception("OPEC fetch failed")
            notes.append(str(exc))

        return ProviderFetchResult(
            benchmarks=benchmarks,
            state_fuels=[],
            raw_payload=raw,
            parser_notes="; ".join(notes) if notes else None,
        )


def parse_stored_payload(raw: dict[str, Any]) -> ProviderFetchResult:
    xml_text = raw.get("xml_text")
    if not isinstance(xml_text, str) or not xml_text.strip():
        return ProviderFetchResult(
            benchmarks=[],
            state_fuels=[],
            raw_payload=raw,
            parser_notes="missing or empty xml_text (legacy payload cannot be replayed)",
        )
    entries, points = _parse_basket_xml(xml_text)
    notes: list[str] = []
    if not points:
        notes.append("OPEC XML contained no parsable basket rows (format may have changed).")
    raw_out = {**raw, "entries": entries[:50]}
    return ProviderFetchResult(
        benchmarks=points,
        state_fuels=[],
        raw_payload=raw_out,
        parser_notes="; ".join(notes) if notes else None,
    )


def _parse_basket_xml(text: str) -> tuple[list[dict[str, Any]], list[BenchmarkPoint]]:
    """Best-effort parse for basket archive XML variants."""
    entries: list[dict[str, Any]] = []
    points: list[BenchmarkPoint] = []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return entries, points

    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag not in {"basketday", "day", "row", "item", "record"}:
            continue
        d_raw = (
            elem.attrib.get("date")
            or elem.attrib.get("day")
            or _child_text(elem, {"date", "day"})
        )
        v_raw = elem.attrib.get("value") or elem.attrib.get("price") or _child_text(
            elem, {"value", "price", "basketvalue"}
        )
        if not d_raw or not v_raw:
            continue
        try:
            d = datetime.fromisoformat(str(d_raw).replace("Z", "+00:00")).date()
            price = Decimal(str(v_raw).replace(",", ""))
        except (ValueError, ArithmeticError):
            continue
        entries.append({"date": str(d), "value": str(price)})
        points.append(
            BenchmarkPoint(
                benchmark=BenchmarkCode.opec_basket,
                observation_date=d,
                price_usd_per_bbl=price,
                confidence_notes="OPEC basket archive XML",
            )
        )
    if not points:
        points.extend(_parse_flat_date_value_elements(root))
    return entries, points


def _child_text(parent: ET.Element, names: set[str]) -> str | None:
    for child in parent:
        t = child.tag.split("}")[-1].lower()
        if t in names and child.text:
            return child.text.strip()
    return None


def _parse_flat_date_value_elements(root: ET.Element) -> list[BenchmarkPoint]:
    out: list[BenchmarkPoint] = []
    for elem in root.iter():
        if elem.text and elem.text.strip():
            continue
        kids = list(elem)
        if len(kids) < 2:
            continue
        texts = [k.text.strip() for k in kids if k.text]
        if len(texts) < 2:
            continue
        # Heuristic: first looks like date, second like decimal
        try:
            d = date.fromisoformat(texts[0][:10])
            price = Decimal(texts[1].replace(",", ""))
        except (ValueError, ArithmeticError, IndexError):
            continue
        out.append(
            BenchmarkPoint(
                benchmark=BenchmarkCode.opec_basket,
                observation_date=d,
                price_usd_per_bbl=price,
                confidence_notes="OPEC basket XML (heuristic row)",
            )
        )
    return out
