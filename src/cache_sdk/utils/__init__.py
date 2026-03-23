"""Utility functions for cache SDK"""

from cache_sdk.utils.hashing import hash_request, hash_string
from cache_sdk.utils.logging import (
    setup_logging,
    get_logger,
    debug,
    info,
    warning,
    error,
    critical,
)
from cache_sdk.utils.helpers import (
    estimate_tokens,
    format_bytes,
    format_duration,
    truncate_string,
)

__all__ = [
    # Hashing
    "hash_request",
    "hash_string",
    # Logging
    "setup_logging",
    "get_logger",
    "debug",
    "info",
    "warning",
    "error",
    "critical",
    # Helpers
    "estimate_tokens",
    "format_bytes",
    "format_duration",
    "truncate_string",
]
