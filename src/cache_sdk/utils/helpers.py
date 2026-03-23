"""Helper utility functions"""


def estimate_tokens(text: str, tokens_per_char: float = 0.25) -> int:
    """
    Estimate token count from text

    Rule of thumb: 1 token ≈ 4 characters
    Or: 1 token ≈ 1 word (roughly)

    Args:
        text: Text to estimate
        tokens_per_char: Tokens per character (default 0.25 = 4 chars/token)

    Returns:
        Estimated token count (minimum 1)
    """
    if not isinstance(text, str):
        return 1
    return max(1, int(len(text) * tokens_per_char))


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
