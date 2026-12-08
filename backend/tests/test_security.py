import pytest
import jwt

from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SECRET = "s" * 40


def test_password_hash_verifies():
    stored = hash_password("correct-horse-1")
    assert verify_password("correct-horse-1", stored)
    assert not verify_password("wrong-password", stored)


def test_password_hash_is_salted_and_not_plain():
    a, b = hash_password("same-password"), hash_password("same-password")
    assert a != b
    assert "same-password" not in a


def test_verify_rejects_garbage_hash():
    assert not verify_password("anything", "not-a-hash")


def test_token_round_trip():
    token = create_access_token("user-123", SECRET, 5)
    assert decode_access_token(token, SECRET)["sub"] == "user-123"


def test_token_rejects_wrong_secret():
    token = create_access_token("user-123", SECRET, 5)
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token, "t" * 40)


def test_expired_token_rejected():
    token = create_access_token("user-123", SECRET, -1)
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token, SECRET)
