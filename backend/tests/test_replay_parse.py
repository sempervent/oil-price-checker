from app.providers.eia import parse_stored_payload


def test_eia_replay_from_stored_minimal_shape() -> None:
    raw = {
        "benchmarks": [
            {
                "product": "EPCWTI",
                "response": {
                    "response": {
                        "data": [
                            {"period": "2024-01-15", "value": "72.5"},
                        ]
                    }
                },
            }
        ],
        "retail": {"response": {"response": {"data": []}}},
    }
    result = parse_stored_payload(raw)
    assert len(result.benchmarks) == 1
    assert str(result.benchmarks[0].price_usd_per_bbl) == "72.5"


def test_opec_replay_requires_xml_text() -> None:
    from app.providers.opec import parse_stored_payload as opec_parse

    r = opec_parse({})
    assert r.parser_notes and "xml_text" in r.parser_notes


def test_opec_replay_minimal_xml() -> None:
    from app.providers.opec import parse_stored_payload as opec_parse

    xml = '<?xml version="1.0"?><root><basketday date="2024-01-15" value="80.12"/></root>'
    r = opec_parse({"xml_text": xml})
    assert len(r.benchmarks) >= 1
