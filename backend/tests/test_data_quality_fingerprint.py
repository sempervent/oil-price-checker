from app.services.data_quality_checks import _fingerprint


def test_fingerprint_stable() -> None:
    a = _fingerprint(("eia", "TX", "regular", "2024-01-01"))
    b = _fingerprint(("eia", "TX", "regular", "2024-01-01"))
    assert a == b
    assert len(a) == 32


def test_fingerprint_differs_on_input() -> None:
    a = _fingerprint(("a",))
    b = _fingerprint(("b",))
    assert a != b
