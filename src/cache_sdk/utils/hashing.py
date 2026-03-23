"""Hashing utilities for cache keys"""

import hashlib
import json


def _hash_hex(text: str, truncate: int = 16) -> str:
    """
    Generate SHA256 hash hex and optionally truncate

    Args:
        text: Text to hash
        truncate: Length to truncate hash to (0 = no truncation)

    Returns:
        Hex hash string
    """
    hash_obj = hashlib.sha256(text.encode())
    hash_hex = hash_obj.hexdigest()
    return hash_hex[:truncate] if truncate > 0 else hash_hex


def hash_request(request: dict, truncate: int = 16) -> str:
    """
    Generate a hash of a request dict

    Args:
        request: Request dictionary to hash
        truncate: Length to truncate hash to (0 = no truncation)

    Returns:
        Hex hash string
    """
    json_str = json.dumps(request, sort_keys=True, default=str)
    return _hash_hex(json_str, truncate)


def hash_string(text: str, truncate: int = 16) -> str:
    """
    Generate a hash of a string

    Args:
        text: String to hash
        truncate: Length to truncate hash to (0 = no truncation)

    Returns:
        Hex hash string
    """
    return _hash_hex(text, truncate)
