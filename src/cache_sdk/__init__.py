"""Cache SDK - Universal prompt caching for AI APIs"""

from cache_sdk.version import __version__
from cache_sdk.core import CacheConfig
from cache_sdk.clients import (
    Anthropic,
    AsyncAnthropic,
    OpenAI,
    AsyncOpenAI,
    GroqClient,
    GroqAsyncClient,
)

# Optional: Gemini support
try:
    from cache_sdk.clients import GeminiClient
except ImportError:
    GeminiClient = None

from cache_sdk.metrics.collector import get_metrics, reset_metrics

__all__ = [
    "__version__",
    # Config
    "CacheConfig",
    # Clients - Anthropic/Claude
    "Anthropic",
    "AsyncAnthropic",
    # Clients - OpenAI
    "OpenAI",
    "AsyncOpenAI",
    # Clients - Google
    "GeminiClient",
    # Clients - Groq
    "GroqClient",
    "GroqAsyncClient",
    # Metrics
    "get_metrics",
    "reset_metrics",
]
