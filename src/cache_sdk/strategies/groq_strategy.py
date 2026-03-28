"""Groq-specific caching strategy"""

import logging
from typing import Any, Dict

from cache_sdk.core.config import CacheConfig
from cache_sdk.core.structures import CacheMetrics, CacheStructure
from cache_sdk.strategies.base import CacheStrategy

logger = logging.getLogger(__name__)


class GroqCacheStrategy(CacheStrategy):
    """Implements caching for Groq API using automatic prefix caching

    IMPORTANT: Only 4 models currently support caching:
    - moonshotai/kimi-k2-instruct-0905
    - openai/gpt-oss-20b
    - openai/gpt-oss-120b
    - openai/gpt-oss-safeguard-20b

    Cache duration: 2 hours (automatic, server-side only)
    No explicit cache control available.
    """

    SUPPORTED_CACHE_MODELS = {
        "moonshotai/kimi-k2-instruct-0905",
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
        "openai/gpt-oss-safeguard-20b",
    }

    def __init__(self, config: CacheConfig):
        super().__init__(config)

    def optimize_request(
        self, request: Dict[str, Any], structure: CacheStructure
    ) -> Dict[str, Any]:
        """
        Groq handles caching automatically

        We validate model support and organize request for better prefix matching.
        Note: Caching only works on 4 specific models. Other models will ignore
        any cached content silently.
        """
        if not self.should_cache(structure):
            return request

        # Check if model supports caching (warn if not)
        model = request.get("model", "").lower()
        if model and model not in self.SUPPORTED_CACHE_MODELS:
            logger.warning(
                f"Model '{model}' may not support Groq caching. "
                f"Supported models: {', '.join(sorted(self.SUPPORTED_CACHE_MODELS))}"
            )

        # Groq does automatic caching with no special parameters needed
        # Just return the request as-is
        # (Future: could add request reordering for better prefix matching)
        return request

    def extract_cache_metrics(self, response: Any) -> CacheMetrics:
        """Extract cache metrics from Groq response

        Note: Groq caching is fully automatic, server-side only.
        No explicit cache creation/control. Caches expire after 2 hours.
        Supported models (limited): moonshotai/kimi-k2, openai/gpt-oss variants
        """
        try:
            usage = getattr(response, "usage", None)

            # Groq exposes cached_tokens in the usage object (2025+)
            # Path: usage.prompt_tokens_details.cached_tokens
            cache_read_tokens = 0
            if usage:
                tokens_details = getattr(usage, "prompt_tokens_details", None)
                if tokens_details:
                    cache_read_tokens = getattr(tokens_details, "cached_tokens", 0)

            cache_hit = cache_read_tokens > 0

            metrics = CacheMetrics(
                provider="groq",
                cache_hit=cache_hit,
                cache_read_tokens=cache_read_tokens,
                cache_write_tokens=0,  # Groq: no explicit cache control
                input_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
                output_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
            )

            return metrics
        except Exception:
            logger.exception("Error extracting Groq cache metrics")
            return CacheMetrics(
                provider="groq",
                cache_hit=False,
                cache_read_tokens=0,
                input_tokens=0,
                output_tokens=0,
            )
