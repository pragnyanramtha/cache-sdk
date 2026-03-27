"""Groq client wrapper with caching support"""

from groq import AsyncGroq, Groq

from cache_sdk.clients.base import BaseAsyncCacheClient, BaseCacheClient
from cache_sdk.clients.proxies import AsyncChatProxy, ChatProxy
from cache_sdk.core.config import CacheConfig


class GroqClient(BaseCacheClient, Groq):
    """
    Drop-in replacement for Groq's Groq client with prompt caching

    Groq handles caching automatically, but this wrapper ensures
    optimal request structure and metrics tracking.

    Usage:
        from cache_sdk import GroqClient
        client = GroqClient(api_key="...")
        response = client.chat.completions.create(...)  # Automatic caching!
    """

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        # Initialize cache config
        cache_config = cache_config or CacheConfig()

        # Extract cache-specific kwargs
        parent_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

        # Initialize parent Groq client
        super().__init__(*args, cache_config=cache_config, **parent_kwargs)

    def _get_provider_name(self) -> str:
        return "groq"

    def __getattr__(self, name):
        """Delegate attribute access"""
        if name == "chat":
            return ChatProxy(self, super(Groq, self).chat)
        return super().__getattr__(name)


class GroqAsyncClient(BaseAsyncCacheClient, AsyncGroq):
    """
    Async drop-in replacement for Groq's AsyncGroq client with prompt caching
    """

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        # Initialize cache config
        cache_config = cache_config or CacheConfig()

        # Extract cache-specific kwargs
        parent_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

        # Initialize parent AsyncGroq client
        super().__init__(*args, cache_config=cache_config, **parent_kwargs)

    def _get_provider_name(self) -> str:
        return "groq"

    def __getattr__(self, name):
        """Delegate attribute access"""
        if name == "chat":
            return AsyncChatProxy(self, super(AsyncGroq, self).chat)
        return super().__getattr__(name)
