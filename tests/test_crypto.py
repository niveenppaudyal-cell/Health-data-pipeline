import pytest
from cryptography.fernet import Fernet, InvalidToken
from app.crypto import encrypt_bytes, decrypt_bytes

@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("FILE_ENCRYPTION_KEY", Fernet.generate_key().decode())

def test_roundtrip():
    data = b"patient,age\nabc,30-39"
    assert decrypt_bytes(encrypt_bytes(data)) == data

def test_ciphertext_hides_content():
    assert b"30-39" not in encrypt_bytes(b"age 30-39")

def test_tampering_detected():
    token = bytearray(encrypt_bytes(b"secret data"))
    token[-5] ^= 1
    with pytest.raises(InvalidToken):
        decrypt_bytes(bytes(token))

def test_wrong_key_fails(monkeypatch):
    token = encrypt_bytes(b"secret data")
    monkeypatch.setenv("FILE_ENCRYPTION_KEY", Fernet.generate_key().decode())
    with pytest.raises(InvalidToken):
        decrypt_bytes(token)
        