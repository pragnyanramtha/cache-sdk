"""Helper utility functions"""

from __future__ import annotations

import json
from typing import Any

DEFAULT_TOKENS_PER_CHAR = 0.24
DEFAULT_TOKENS_PER_WORD = 0.2
NEWLINE_TOKEN_WEIGHT = 0.15
SYMBOL_TOKEN_WEIGHT = 0.05
MIN_TOKEN_ESTIMATE = 1


def _normalize_text(value: Any) -> str:
    """Convert arbitrary content to a string for token estimation."""
    if isinstance(value, str):
        return value
    try:
        return json.dumps(value, default=str)
    except Exception:
        return str(value)


def estimate_tokens(
    text: Any,
    tokens_per_char: float = DEFAULT_TOKENS_PER_CHAR,
    tokens_per_word: float = DEFAULT_TOKENS_PER_WORD,
    provider: str | None = None,
) -> int:
    """
    Estimate token count from text with lightweight heuristics.

    The default model assumes ~4 chars per token and lightly weights words,
    newlines, and symbols to better approximate modern tokenizers while staying
    dependency-free.

    Args:
        text: Text (or JSON-serializable object) to estimate
        tokens_per_char: Base tokens-per-character ratio
        tokens_per_word: Supplemental tokens-per-word ratio
        provider: Optional provider hint for future adjustments

    Returns:
        Estimated token count (minimum 1)
    """
    normalized = _normalize_text(text)
    char_count = len(normalized)
    word_count = len(normalized.split())
    newline_count = normalized.count("\n")
    symbol_count = sum(1 for ch in normalized if not ch.isalnum() and not ch.isspace())

    base_tokens = char_count * tokens_per_char
    word_tokens = word_count * tokens_per_word
    newline_tokens = newline_count * NEWLINE_TOKEN_WEIGHT
    symbol_tokens = symbol_count * SYMBOL_TOKEN_WEIGHT

    estimate = base_tokens + word_tokens + newline_tokens + symbol_tokens

    return max(MIN_TOKEN_ESTIMATE, int(estimate))


def format_bytes(num_bytes: int) -> str:
    """Format bytes to human-readable string"""
    for unit in ["B", "KB", "MB", "GB"]:
        if num_bytes < 1024:
            return f"{num_bytes:.1f}{unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f}TB"


def format_duration(seconds: float) -> str:
    """Format seconds to human-readable string"""
    if seconds < 1:
        return f"{seconds*1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        return f"{seconds/60:.1f}m"
    else:
        return f"{seconds/3600:.1f}h"


def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate string to max length with suffix"""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix
