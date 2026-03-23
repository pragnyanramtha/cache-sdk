"""Claude (Anthropic) client wrapper with caching support"""

from anthropic import Anthropic, AsyncAnthropic
from cache_sdk.clients.base import BaseCacheClient, BaseAsyncCacheClient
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
        cache_kwargs = {k: v for k, v in kwargs.items() if k.startswith("cache_")}
        parent_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

        # Initialize parent Anthropic client
        super().__init__(*args, cache_config=cache_config, **parent_kwargs)

        # Store reference to parent's messages manager for proxy access
        self._parent_messages = Anthropic.messages.fget(self)

    def _get_provider_name(self) -> str:
        return "claude"

    def messages_create(self, **kwargs):
        """Wrapper around messages.create with caching"""
        # Create request dict from kwargs
        request = dict(kwargs)

        # Optimize for caching
        optimized_request = self._optimize_request(request)

        # Call parent's create with optimized request
        response = super().messages.create(**optimized_request)

        # Record metrics
        self._record_metrics(response)

        return response

    def __getattr__(self, name):
        """Delegate attribute access to parent Anthropic client"""
        # Intercept messages.create
        if name == "messages":
            return MessageProxy(self)
        return super().__getattr__(name)


class MessageProxy:
    """Proxy for messages attribute to intercept create calls"""

    def __init__(self, client: ClaudeClient):
        self.client = client
        # Get the parent's messages manager stored during client init
        self._messages = client._parent_messages

    def create(self, **kwargs):
        """Intercept create with caching"""
        return self.client.messages_create(**kwargs)

    def stream(self, **kwargs):
        """Intercept stream with caching"""
        # Optimize request for streaming
        request = dict(kwargs)
        optimized_request = self.client._optimize_request(request)

        # Stream with optimized request
        stream = self._messages.stream(**optimized_request)
        
        # Wrap stream to record metrics on completion
        return StreamProxy(stream, self.client)

    def __getattr__(self, name):
        """Delegate other attributes to parent messages"""
        return getattr(self._messages, name)


class StreamProxy:
    """Proxy for stream to record metrics after streaming completes"""

    def __init__(self, stream, client):
        self.stream = stream
        self.client = client

    def __enter__(self):
        return self.stream.__enter__()

    def __exit__(self, *args):
        result = self.stream.__exit__(*args)
        # Record metrics from the completed stream
        if hasattr(self.stream, "get_final_message"):
            response = self.stream.get_final_message()
            self.client._record_metrics(response)
        return result

    def __iter__(self):
        return iter(self.stream)

    def __getattr__(self, name):
        return getattr(self.stream, name)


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
        # Create request dict from kwargs
        request = dict(kwargs)

        # Optimize for caching
        optimized_request = self._optimize_request(request)

        # Call parent's create with optimized request
        response = await super().messages.create(**optimized_request)

        # Record metrics
        self._record_metrics(response)

        return response

    def __getattr__(self, name):
        """Delegate attribute access to parent AsyncAnthropic client"""
        if name == "messages":
            return AsyncMessageProxy(self)
        return super().__getattr__(name)


class AsyncMessageProxy:
    """Proxy for async messages attribute to intercept create calls"""

    def __init__(self, client: ClaudeAsyncClient):
        self.client = client
        # Get the parent's messages manager stored during client init
        self._messages = client._parent_messages

    async def create(self, **kwargs):
        """Intercept async create with caching"""
        return await self.client.messages_create(**kwargs)

    def stream(self, **kwargs):
        """Intercept async stream with caching"""
        # Optimize request for streaming
        request = dict(kwargs)
        optimized_request = self.client._optimize_request(request)

        # Stream with optimized request
        stream = self._messages.stream(**optimized_request)

        # Wrap stream to record metrics on completion
        return StreamProxy(stream, self.client)

    def __getattr__(self, name):
        """Delegate other attributes to parent messages"""
        return getattr(self._messages, name)
