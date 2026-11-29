import os
from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()

def _fernet() -> Fernet:
    return Fernet(os.environ["FILE_ENCRYPTION_KEY"].encode())

def encrypt_bytes(data: bytes) -> bytes:
    return _fernet().encrypt(data)

def decrypt_bytes(token: bytes) -> bytes:
    """Raises InvalidToken if the key is wrong or the file was tampered with."""
    return _fernet().decrypt(token)