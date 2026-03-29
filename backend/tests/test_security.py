from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_roundtrip() -> None:
    h = hash_password("secret-password-123")
    assert verify_password("secret-password-123", h)
    assert not verify_password("wrong", h)


def test_jwt_roundtrip() -> None:
    token, _jti = create_access_token("user@example.com")
    parsed = decode_access_token(token)
    assert parsed is not None
    assert parsed[0] == "user@example.com"
    assert len(parsed[1]) > 0
