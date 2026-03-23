"""Hashing utilities for cache keys"""

import hashlib
import json


def hash_request(request: dict, truncate: int = 16) -> str:
    """
    Generate a hash of a request dict

    Args:
        request: Request dictionary to hash
        truncate: Length to truncate hash to (0 = no truncation)

    Returns:
        Hex hash string
    """
    # Create a sorted JSON representation for consistent hashing
    json_str = json.dumps(request, sort_keys=True, default=str)
    hash_obj = hashlib.sha256(json_str.encode())
    hash_hex = hash_obj.hexdigest()

    if truncate > 0:
        return hash_hex[:truncate]
    return hash_hex


def hash_string(text: str, truncate: int = 16) -> str:
    """
    Generate a hash of a string

    Args:
        text: String to hash
        truncate: Length to truncate hash to (0 = no truncation)

    Returns:
        Hex hash string
    """
    hash_obj = hashlib.sha256(text.encode())
    hash_hex = hash_obj.hexdigest()

    if truncate > 0:
        return hash_hex[:truncate]
    return hash_hex
