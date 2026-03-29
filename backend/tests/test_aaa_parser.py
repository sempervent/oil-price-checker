from pathlib import Path

from app.providers.aaa import _parse_aaa_html


def test_aaa_table_fallback() -> None:
    html = Path(__file__).parent.joinpath("fixtures", "aaa_sample.html").read_text()
    raw: dict = {"parsed": []}
    pts = _parse_aaa_html(html, raw)
    postals = {p.state_postal for p in pts}
    assert "CA" in postals or "TN" in postals
