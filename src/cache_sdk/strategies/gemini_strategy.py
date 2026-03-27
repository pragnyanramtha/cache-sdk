"""Google Gemini-specific caching strategy"""

import logging
from typing import Any, Dict

from cache_sdk.core.config import CacheConfig
from cache_sdk.core.structures import CacheMetrics, CacheStructure
from cache_sdk.strategies.base import CacheStrategy

logger = logging.getLogger(__name__)


class GeminiCacheStrategy(CacheStrategy):
    """Implements caching for Google Gemini API using explicit caches

    VERIFIED API Details (2026-03-23):

    Cache Creation:
    - Endpoint: POST https://generativelanguage.googleapis.com/v1beta/cachedContents
    - Requires model, optional systemInstruction, tools, toolConfig, displayName

    TTL Format (IMPORTANT - Duration seconds):
    - NOT "1h" but "3600s" (seconds format required)
    - Examples: "300s" (5m), "3600s" (1h), "86400s" (24h)

    systemInstruction Structure:
    {
        "parts": [{"text": "Your instructions..."}],
        "role": "user"
    }

    CRUD Operations Available:
    - POST /v1beta/cachedContents - create
    - GET /v1beta/cachedContents - list
    - GET /v1beta/cachedContents/{id} - get one
    - PATCH /v1beta/cachedContents/{id} - update TTL/expireTime
    - DELETE /v1beta/cachedContents/{id} - delete

    Using Cache in generateContent:
    - Pass cached_content field with cache name: "cachedContents/{id}"

    Response Metrics:
    - usageMetadata on CachedContent resource
    - usageMetadata on GenerateContent response (when using cache)
    """

    def __init__(self, config: CacheConfig):
        super().__init__(config)
        self._cache_ids = {}  # Track cache IDs for reuse

    def optimize_request(
        self, request: Dict[str, Any], structure: CacheStructure
    ) -> Dict[str, Any]:
        """
        Prepare Gemini request for caching

        IMPORTANT: Gemini requires explicit cache creation via REST API before use.
        This method marks requests for cache creation, but the actual cache creation
        must be handled by the client calling the Gemini cache API endpoint:
        POST https://generativelanguage.googleapis.com/v1beta/cachedContents

        See: FIXES_RECOMMENDED.md for implementation details
        """
        try:
            if not self.should_cache(structure):
                return request

            optimized = dict(request)

            # Add cache metadata for client-side cache creation
            optimized["_cache_metadata"] = {
                "should_create_cache": True,
                "display_name": self.config.gemini_cache_display_name
                or f"cache_{structure.provider}",
                "ttl": self.config.gemini_cache_ttl,
            }

            logger.info(
                "Gemini cache creation required - "
                "client must call API to create explicit cache. "
                "See documentation for setup instructions."
            )

            return optimized
        except Exception:
            logger.exception("Error optimizing Gemini request for caching")
            logger.warning("Falling back to non-cached request")
            return request

    def extract_cache_metrics(self, response: Any) -> CacheMetrics:
        """Extract cache metrics from Gemini response"""
        try:
            usage_metadata = getattr(response, "usage_metadata", None)

            cache_read_tokens = 0
            if usage_metadata:
                cache_read_tokens = getattr(
                    usage_metadata, "cached_content_input_token_count", 0
                )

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
        except Exception:
            logger.exception("Error extracting Gemini cache metrics")
            return CacheMetrics(
                provider="gemini",
                cache_hit=False,
                cache_read_tokens=0,
                input_tokens=0,
                output_tokens=0,
            )
