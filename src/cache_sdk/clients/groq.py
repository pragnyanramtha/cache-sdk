"""Groq client wrapper with caching support"""

from groq import Groq, AsyncGroq
from cache_sdk.clients.base import BaseCacheClient, BaseAsyncCacheClient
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
            return GroqChatProxy(self)
        return super().__getattr__(name)


class GroqChatProxy:
    """Proxy for chat attribute"""

    def __init__(self, client: GroqClient):
        self.client = client
        self._chat = super(Groq, client).chat

    def __getattr__(self, name):
        """Intercept completions"""
        if name == "completions":
            return GroqCompletionsProxy(self.client, self._chat.completions)
        return getattr(self._chat, name)


class GroqCompletionsProxy:
    """Proxy for chat.completions"""

    def __init__(self, client: GroqClient, completions):
        self.client = client
        self._completions = completions

    def create(self, **kwargs):
        """Intercept create with caching"""
        request = dict(kwargs)
        optimized_request = self.client._optimize_request(request)

        response = self._completions.create(**optimized_request)
        self.client._record_metrics(response)

        return response

    def __getattr__(self, name):
        """Delegate other attributes"""
        return getattr(self._completions, name)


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
            return AsyncGroqChatProxy(self)
        return super().__getattr__(name)


class AsyncGroqChatProxy:
    """Proxy for async chat attribute"""

    def __init__(self, client: GroqAsyncClient):
        self.client = client
        self._chat = super(AsyncGroq, client).chat

    def __getattr__(self, name):
        """Intercept completions"""
        if name == "completions":
            return AsyncGroqCompletionsProxy(self.client, self._chat.completions)
        return getattr(self._chat, name)


class AsyncGroqCompletionsProxy:
    """Proxy for async chat.completions"""

    def __init__(self, client: GroqAsyncClient, completions):
        self.client = client
        self._completions = completions

    async def create(self, **kwargs):
        """Intercept async create with caching"""
        request = dict(kwargs)
        optimized_request = self.client._optimize_request(request)

        response = await self._completions.create(**optimized_request)
        self.client._record_metrics(response)

        return response

    def __getattr__(self, name):
        """Delegate other attributes"""
        return getattr(self._completions, name)
