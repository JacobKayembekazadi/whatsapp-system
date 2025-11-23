"""Utility helpers for validating and normalizing data."""
from __future__ import annotations

import re
from typing import Optional, Tuple

import phonenumbers


PHONE_PATTERN = re.compile(r"^\+?[1-9]\d{7,14}$")


def normalize_phone(phone: str, region: str = "ZA") -> str:
    """Normalize phone numbers to E.164 format."""
    number = phonenumbers.parse(phone, region)
    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)


def is_valid_phone(phone: str) -> bool:
    """Validate basic structure before hitting phonenumbers parser."""
    return bool(PHONE_PATTERN.match(phone.replace(" ", "")))


def validate_and_normalize_phone(phone: str, region: str = "ZA") -> Tuple[bool, Optional[str]]:
    """Return (is_valid, normalized_phone)."""
    if not is_valid_phone(phone):
        return False, None
    try:
        normalized = normalize_phone(phone, region)
        return True, normalized
    except phonenumbers.NumberParseException:
        return False, None


