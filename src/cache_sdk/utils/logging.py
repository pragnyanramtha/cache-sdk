"""Logging setup for cache SDK"""

import logging
import sys


# Create logger
logger = logging.getLogger("cache_sdk")


def setup_logging(level: str = "INFO", stream=None) -> logging.Logger:
    """
    Setup logging for cache SDK

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        stream: Stream to log to (default: sys.stderr)

    Returns:
        Configured logger
    """
    if stream is None:
        stream = sys.stderr

    # Set level
    logger.setLevel(getattr(logging, level.upper()))

    # Remove existing handlers
    logger.handlers.clear()

    # Create handler
    handler = logging.StreamHandler(stream)
    handler.setLevel(getattr(logging, level.upper()))

    # Create formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)

    # Add handler
    logger.addHandler(handler)

    return logger


def get_logger() -> logging.Logger:
    """Get the cache SDK logger"""
    if not logger.handlers:
        setup_logging()
    return logger


def debug(msg: str, *args, **kwargs):
    """Log debug message"""
    get_logger().debug(msg, *args, **kwargs)


def info(msg: str, *args, **kwargs):
    """Log info message"""
    get_logger().info(msg, *args, **kwargs)


def warning(msg: str, *args, **kwargs):
    """Log warning message"""
    get_logger().warning(msg, *args, **kwargs)


def error(msg: str, *args, **kwargs):
    """Log error message"""
    get_logger().error(msg, *args, **kwargs)


def critical(msg: str, *args, **kwargs):
    """Log critical message"""
    get_logger().critical(msg, *args, **kwargs)
