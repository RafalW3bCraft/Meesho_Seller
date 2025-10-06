import base64
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from config import config


class SecurityError(Exception):
    pass


def generate_encryption_key(password: str) -> bytes:
    fixed_salt = hashlib.sha256(f"{password}:wb-ad-optimizer".encode()).digest()[:16]

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=fixed_salt,
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key


def get_encryption_cipher() -> Fernet:
    if not config.SESSION_SECRET:
        raise SecurityError("SESSION_SECRET not configured")

    try:
        key = generate_encryption_key(config.SESSION_SECRET)
        return Fernet(key)
    except Exception as e:
        raise SecurityError(f"Failed to initialize cipher: {str(e)}")


def encrypt_token(token: str) -> str:
    try:
        cipher = get_encryption_cipher()
        encrypted_bytes = cipher.encrypt(token.encode())
        return base64.b64encode(encrypted_bytes).decode()
    except Exception as e:
        raise SecurityError(f"Token encryption failed: {str(e)}")


def decrypt_token(encrypted_token: str) -> str:
    try:
        cipher = get_encryption_cipher()
        encrypted_bytes = base64.b64decode(encrypted_token.encode())
        decrypted_bytes = cipher.decrypt(encrypted_bytes)
        return decrypted_bytes.decode()
    except Exception as e:
        raise SecurityError(f"Token decryption failed: {str(e)}")


def validate_meesho_credentials(merchant_id: str, secret_key: str) -> bool:
    if not merchant_id or not isinstance(merchant_id, str):
        return False
    
    if not secret_key or not isinstance(secret_key, str):
        return False

    if len(merchant_id) < 5:
        return False

    if len(secret_key) < 20:
        return False

    return True
