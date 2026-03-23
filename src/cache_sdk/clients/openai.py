"""OpenAI client wrapper with caching support"""

from openai import OpenAI, AsyncOpenAI
from cache_sdk.clients.base import BaseCacheClient, BaseAsyncCacheClient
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
            return ChatProxy(self)
        return super().__getattr__(name)


class ChatProxy:
    """Proxy for chat attribute to intercept completions calls"""

    def __init__(self, client: OpenAIClient):
        self.client = client
        self._chat = super(OpenAI, client).chat

    def __getattr__(self, name):
        """Delegate to chat, but intercept completions"""
        if name == "completions":
            return CompletionsProxy(self.client, self._chat.completions)
        return getattr(self._chat, name)


class CompletionsProxy:
    """Proxy for chat.completions to intercept create calls"""

    def __init__(self, client: OpenAIClient, completions):
        self.client = client
        self._completions = completions

    def create(self, **kwargs):
        """Intercept create with caching"""
        # Convert to request format
        request = dict(kwargs)

        # Optimize for caching
        optimized_request = self.client._optimize_request(request)

        # Call parent's create
        response = self._completions.create(**optimized_request)

        # Record metrics
        self.client._record_metrics(response)

        return response

    def __getattr__(self, name):
        """Delegate other attributes"""
        return getattr(self._completions, name)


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
            return AsyncChatProxy(self)
        return super().__getattr__(name)


class AsyncChatProxy:
    """Proxy for async chat attribute"""

    def __init__(self, client: OpenAIAsyncClient):
        self.client = client
        self._chat = super(AsyncOpenAI, client).chat

    def __getattr__(self, name):
        """Delegate to chat, but intercept completions"""
        if name == "completions":
            return AsyncCompletionsProxy(self.client, self._chat.completions)
        return getattr(self._chat, name)


class AsyncCompletionsProxy:
    """Proxy for async chat.completions to intercept create calls"""

    def __init__(self, client: OpenAIAsyncClient, completions):
        self.client = client
        self._completions = completions

    async def create(self, **kwargs):
        """Intercept async create with caching"""
        # Convert to request format
        request = dict(kwargs)

        # Optimize for caching
        optimized_request = self.client._optimize_request(request)

        # Call parent's create
        response = await self._completions.create(**optimized_request)

        # Record metrics
        self.client._record_metrics(response)

        return response

    def __getattr__(self, name):
        """Delegate other attributes"""
        return getattr(self._completions, name)
