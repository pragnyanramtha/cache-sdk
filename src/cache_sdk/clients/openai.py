"""OpenAI client wrapper with caching support"""

from openai import AsyncOpenAI, OpenAI

from cache_sdk.clients.base import BaseAsyncCacheClient, BaseCacheClient
from cache_sdk.clients.proxies import AsyncChatProxy, ChatProxy
from cache_sdk.core.config import CacheConfig


class OpenAIClient(BaseCacheClient, OpenAI):
    """
    Drop-in replacement for OpenAI's OpenAI client with prompt caching

    Usage:
        from cache_sdk import OpenAI
        client = OpenAI(api_key="...")
        response = client.chat.completions.create(...)  # Automatic caching!
    """

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        # Initialize cache config first
        cache_config = cache_config or CacheConfig()

        # Extract cache-specific kwargs
        parent_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

        # Initialize parent OpenAI client
        super().__init__(*args, cache_config=cache_config, **parent_kwargs)

    def _get_provider_name(self) -> str:
        return "openai"

    def __getattr__(self, name):
        """Delegate attribute access to parent OpenAI client"""
        if name == "chat":
            return ChatProxy(self, super(OpenAI, self).chat)
        return super().__getattr__(name)


class OpenAIAsyncClient(BaseAsyncCacheClient, AsyncOpenAI):
    """
    Async drop-in replacement for OpenAI's AsyncOpenAI client with prompt caching

    Usage:
        from cache_sdk import AsyncOpenAI
        client = AsyncOpenAI(api_key="...")
        response = await client.chat.completions.create(...)  # Automatic caching!
    """

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        # Initialize cache config first
        cache_config = cache_config or CacheConfig()

        # Extract cache-specific kwargs
        parent_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

        # Initialize parent AsyncOpenAI client
        super().__init__(*args, cache_config=cache_config, **parent_kwargs)

    def _get_provider_name(self) -> str:
        return "openai"

    def __getattr__(self, name):
        """Delegate attribute access to parent AsyncOpenAI client"""
        if name == "chat":
            return AsyncChatProxy(self, super(AsyncOpenAI, self).chat)
        return super().__getattr__(name)
