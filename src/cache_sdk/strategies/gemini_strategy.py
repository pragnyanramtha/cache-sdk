"""Google Gemini-specific caching strategy"""

from cache_sdk.strategies.base import CacheStrategy
from cache_sdk.core.structures import CacheStructure, CacheMetrics
from cache_sdk.core.config import CacheConfig


class GeminiCacheStrategy(CacheStrategy):
    """Implements caching for Google Gemini API using explicit caches"""

    def __init__(self, config: CacheConfig):
        super().__init__(config)
        self._cache_ids = {}  # Track cache IDs for reuse

    def optimize_request(self, request: dict, structure: CacheStructure) -> dict:
        """
        Prepare Gemini request for caching

        Gemini requires creating explicit caches beforehand,
        so we mark the request for cache creation if needed
        """
        if not self.should_cache(structure):
            return request

        optimized = dict(request)

        # Add cache metadata for later processing by client
        optimized["_cache_metadata"] = {
            "should_create_cache": True,
            "display_name": self.config.gemini_cache_display_name
            or f"cache_{structure.provider}",
            "ttl": self.config.gemini_cache_ttl,
        }

        return optimized

    def extract_cache_metrics(self, response) -> CacheMetrics:
        """Extract cache metrics from Gemini response"""
        usage_metadata = getattr(response, "usage_metadata", None)

        cache_read_tokens = 0
        if usage_metadata:
            cache_read_tokens = getattr(usage_metadata, "cached_content_input_token_count", 0)

        cache_hit = cache_read_tokens > 0

        metrics = CacheMetrics(
            provider="gemini",
            cache_hit=cache_hit,
            cache_read_tokens=cache_read_tokens,
            cache_write_tokens=0,
            input_tokens=getattr(usage_metadata, "prompt_token_count", 0)
            if usage_metadata
            else 0,
            output_tokens=getattr(usage_metadata, "candidates_token_count", 0)
            if usage_metadata
            else 0,
        )

        return metrics
