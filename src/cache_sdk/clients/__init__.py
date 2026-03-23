"""Client wrappers for LLM providers with caching support"""

from cache_sdk.clients.claude import ClaudeClient, ClaudeAsyncClient
from cache_sdk.clients.openai import OpenAIClient, OpenAIAsyncClient

# Try to import Gemini (optional)
try:
    from cache_sdk.clients.gemini import GeminiClient
except ImportError:
    GeminiClient = None

from cache_sdk.clients.groq import GroqClient, GroqAsyncClient

# Alias imports for convenience (match provider names exactly)
Anthropic = ClaudeClient
AsyncAnthropic = ClaudeAsyncClient

OpenAI = OpenAIClient
AsyncOpenAI = OpenAIAsyncClient

__all__ = [
    "ClaudeClient",
    "ClaudeAsyncClient",
    "OpenAIClient",
    "OpenAIAsyncClient",
    "GeminiClient",
    "GroqClient",
    "GroqAsyncClient",
    # Aliases
    "Anthropic",
    "AsyncAnthropic",
    "OpenAI",
    "AsyncOpenAI",
]
