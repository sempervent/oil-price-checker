from decimal import Decimal
from pathlib import Path

from app.models.enums import BenchmarkCode
from app.providers.opec import _parse_basket_xml


def test_opec_parses_sample_xml() -> None:
    xml = Path(__file__).parent.joinpath("fixtures", "opec_sample.xml").read_text()
    entries, points = _parse_basket_xml(xml)
    assert entries
    by_date = {p.observation_date.isoformat(): p for p in points}
    assert by_date["2024-01-03"].benchmark == BenchmarkCode.opec_basket
    assert by_date["2024-01-03"].price_usd_per_bbl == Decimal("79.45")
