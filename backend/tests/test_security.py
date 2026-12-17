from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip() -> None:
    hashed = hash_password("admindfl123")
    assert hashed != "admindfl123"
    assert verify_password("admindfl123", hashed)
    assert not verify_password("incorrecta", hashed)


def test_access_token_roundtrip() -> None:
    token = create_access_token(subject="user-id", role="admin")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-id"
    assert payload["role"] == "admin"
