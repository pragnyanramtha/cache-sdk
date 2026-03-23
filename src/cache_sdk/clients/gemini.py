"""Google Gemini client wrapper with caching support"""

try:
    from google import genai
except ImportError:
    genai = None

from cache_sdk.clients.base import BaseCacheClient
from cache_sdk.core.config import CacheConfig


class GeminiClient(BaseCacheClient):
    """
    Drop-in replacement for Google's genai.Client with prompt caching

    Note: Gemini requires explicit cache creation, so this wrapper
    manages caches transparently.

    Usage:
        from cache_sdk import GeminiClient
        client = GeminiClient(api_key="...")
        response = client.models.generate_content(...)  # Automatic caching!
    """

    def __init__(self, api_key: str = None, cache_config: CacheConfig = None, **kwargs):
        # Initialize cache config
        cache_config = cache_config or CacheConfig()

        # Extract cache-specific kwargs
        parent_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

        # Initialize Gemini client
        self._client = genai.Client(api_key=api_key, **parent_kwargs)

        # Initialize cache tracking
        BaseCacheClient.__init__(self, cache_config=cache_config)

    def _get_provider_name(self) -> str:
        return "gemini"

    def __getattr__(self, name):
        """Delegate to Gemini client"""
        if name == "models":
            return ModelsProxy(self)
        return getattr(self._client, name)


class ModelsProxy:
    """Proxy for models attribute"""

    def __init__(self, client: GeminiClient):
        self.client = client
        self._models = client._client.models

    def generate_content(self, **kwargs):
        """Intercept generate_content with caching support"""
        # Create request
        request = dict(kwargs)

        # Optimize for caching
        optimized_request = self.client._optimize_request(request)

        # Call Gemini API
        response = self._models.generate_content(**optimized_request)

        # Record metrics
        self.client._record_metrics(response)

        return response

    def __getattr__(self, name):
        """Delegate other methods"""
        return getattr(self._models, name)
