"""Caching strategies for different providers"""

from cache_sdk.strategies.base import CacheStrategy
from cache_sdk.strategies.claude_strategy import ClaudeCacheStrategy
from cache_sdk.strategies.openai_strategy import OpenAICacheStrategy
from cache_sdk.strategies.gemini_strategy import GeminiCacheStrategy
from cache_sdk.strategies.groq_strategy import GroqCacheStrategy

__all__ = [
    "CacheStrategy",
    "ClaudeCacheStrategy",
    "OpenAICacheStrategy",
    "GeminiCacheStrategy",
    "GroqCacheStrategy",
]


def get_strategy(provider: str, config) -> CacheStrategy:
    """Factory function to get the appropriate strategy for a provider"""
    provider_lower = provider.lower()

    if provider_lower in ("claude", "anthropic"):
        return ClaudeCacheStrategy(config)
    elif provider_lower == "openai":
        return OpenAICacheStrategy(config)
    elif provider_lower in ("gemini", "google"):
        return GeminiCacheStrategy(config)
    elif provider_lower == "groq":
        return GroqCacheStrategy(config)
    else:
        raise ValueError(f"Unknown provider: {provider}")
