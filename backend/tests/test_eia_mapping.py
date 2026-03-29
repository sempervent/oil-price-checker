from app.providers.eia import _normalize_state_area


def test_normalize_state_area_two_letter() -> None:
    assert _normalize_state_area("TX") == "TX"


def test_normalize_state_area_name() -> None:
    assert _normalize_state_area("CALIFORNIA") == "CA"
