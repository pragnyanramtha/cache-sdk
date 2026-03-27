"""Claude (Anthropic) client wrapper with caching support"""

from anthropic import Anthropic, AsyncAnthropic

from cache_sdk.clients.base import BaseAsyncCacheClient, BaseCacheClient
from cache_sdk.clients.proxies import AsyncMessageProxy, MessageProxy
from cache_sdk.core.config import CacheConfig


class ClaudeClient(BaseCacheClient, Anthropic):
    """
    Drop-in replacement for Anthropic's Anthropic client with prompt caching

    Usage:
        from cache_sdk import Anthropic
        client = Anthropic(api_key="...")
        response = client.messages.create(...)  # Automatic caching!
    """

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        # Initialize cache config first
        cache_config = cache_config or CacheConfig()

        # Extract cache-specific kwargs before passing to parent
        parent_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

        # Initialize parent Anthropic client
        super().__init__(*args, cache_config=cache_config, **parent_kwargs)

        # Store reference to parent's messages manager for proxy access
        self._parent_messages = Anthropic.messages.fget(self)

    def _get_provider_name(self) -> str:
        return "claude"

    def messages_create(self, **kwargs):
        """Wrapper around messages.create with caching"""
        return self._execute_cached(super().messages.create, dict(kwargs))

    def __getattr__(self, name):
        """Delegate attribute access to parent Anthropic client"""
        # Intercept messages.create
        if name == "messages":
            return MessageProxy(self, self._parent_messages)
        return super().__getattr__(name)

class ClaudeAsyncClient(BaseAsyncCacheClient, AsyncAnthropic):
    """
    Async drop-in replacement for Anthropic's AsyncAnthropic client with prompt caching

    Usage:
        from cache_sdk import AsyncAnthropic
        client = AsyncAnthropic(api_key="...")
        response = await client.messages.create(...)  # Automatic caching!
    """

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        # Initialize cache config first
        cache_config = cache_config or CacheConfig()

        # Extract cache-specific kwargs
        parent_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

        # Initialize parent AsyncAnthropic client
        super().__init__(*args, cache_config=cache_config, **parent_kwargs)

        # Store reference to parent's messages manager for proxy access
        self._parent_messages = AsyncAnthropic.messages.fget(self)

    def _get_provider_name(self) -> str:
        return "claude"

    async def messages_create(self, **kwargs):
        """Async wrapper around messages.create with caching"""
        return await self._execute_cached_async(super().messages.create, dict(kwargs))

    def __getattr__(self, name):
        """Delegate attribute access to parent AsyncAnthropic client"""
        if name == "messages":
            return AsyncMessageProxy(self, self._parent_messages)
        return super().__getattr__(name)
