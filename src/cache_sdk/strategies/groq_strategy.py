"""Groq-specific caching strategy"""

import logging
from cache_sdk.strategies.base import CacheStrategy
from cache_sdk.core.structures import CacheStructure, CacheMetrics
from cache_sdk.core.config import CacheConfig

logger = logging.getLogger(__name__)


class GroqCacheStrategy(CacheStrategy):
    """Implements caching for Groq API using automatic prefix caching"""

    def __init__(self, config: CacheConfig):
        super().__init__(config)

    def optimize_request(self, request: dict, structure: CacheStructure) -> dict:
        """
        Groq handles caching automatically

        We just ensure the request structure is stable for prefix matching
        by organizing static content first
        """
        if not self.should_cache(structure):
            return request

        # Groq does automatic caching with no special parameters needed
        # Just return the request as-is
        # (Future: could add request reordering for better prefix matching)
        return request

    def extract_cache_metrics(self, response) -> CacheMetrics:
        """Extract cache metrics from Groq response"""
        try:
            usage = getattr(response, "usage", None)

            # Groq now exposes cached_tokens in the usage object (2025+)
            cache_read_tokens = 0
            if usage:
                cache_read_tokens = getattr(usage, "cached_tokens", 0)

            cache_hit = cache_read_tokens > 0

            metrics = CacheMetrics(
                provider="groq",
                cache_hit=cache_hit,
                cache_read_tokens=cache_read_tokens,
                cache_write_tokens=0,
                input_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
                output_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
            )

            return metrics
        except Exception as e:
            logger.exception("Error extracting Groq cache metrics")
            return CacheMetrics(
                provider="groq",
                cache_hit=False,
                cache_read_tokens=0,
                input_tokens=0,
                output_tokens=0,
            )
