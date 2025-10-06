import re
from typing import Optional
from aiogram.types import User as TelegramUser


def is_valid_telegram_user(user: Optional[TelegramUser]) -> bool:
    if not user:
        return False

    if not user.id or user.is_bot:
        return False

    if not isinstance(user.id, int) or user.id <= 0:
        return False

    return True


def validate_gstin(gstin: str) -> bool:
    if not gstin or not isinstance(gstin, str):
        return False

    gstin = gstin.strip().upper()
    
    if len(gstin) != 15:
        return False

    pattern = re.compile(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$')
    if not pattern.match(gstin):
        return False

    return True


def validate_pan(pan: str) -> bool:
    if not pan or not isinstance(pan, str):
        return False

    pan = pan.strip().upper()
    
    if len(pan) != 10:
        return False

    pattern = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$')
    if not pattern.match(pan):
        return False

    return True


def sanitize_input(text: str, max_length: int = 1000) -> str:
    if not text or not isinstance(text, str):
        return ""

    text = re.sub(r'<[^>]*>', '', text)

    text = text.strip()

    if len(text) > max_length:
        text = text[:max_length]

    return text
