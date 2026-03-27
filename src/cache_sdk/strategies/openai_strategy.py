"""OpenAI-specific caching strategy"""

import hashlib
import logging
from typing import Any, Dict

from cache_sdk.core.config import CacheConfig
from cache_sdk.core.structures import CacheMetrics, CacheStructure
from cache_sdk.strategies.base import CacheStrategy

logger = logging.getLogger(__name__)


class OpenAICacheStrategy(CacheStrategy):
    """Implements caching for OpenAI API using prompt_cache_key and retention policy

    VERIFIED Parameters (2026-03-23):
    - prompt_cache_key: Combines with prefix hash for routing and cache hits
    - prompt_cache_retention: "in_memory" (default) or "24h" (extended)

    Cache Mechanics:
    - Automatic caching (no extra code needed)
    - Min 1024 tokens required for cache eligibility
    - In-memory: 5-10 min lifetime, up to 1h off-peak
    - 24h: Full 24-hour retention available
    - Per-organization (not shared across orgs)
    - Overflow: If same prefix+key exceeds ~15 RPM, routes to extra machines

    Models Supporting Caching:
    - gpt-5.4, gpt-5.2, gpt-5.1, gpt-5.1-codex variants
    - gpt-5, gpt-4.1 and newer
    - Requires gpt-4o or newer

    Response Structure:
    usage: {
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        prompt_tokens_details: {
            cached_tokens: int,
            regular_tokens: int  # (prompt_tokens - cached_tokens)
        }
    }
    """

    VALID_RETENTION_POLICIES = {"in_memory", "24h"}
    CACHE_KEY_LENGTH = 16

    def __init__(self, config: CacheConfig):
        super().__init__(config)
        self._cache_key_cache = {}  # Local cache of generated cache keys

        # Validate retention policy
        if config.openai_retention_policy not in self.VALID_RETENTION_POLICIES:
            logger.warning(
                f"OpenAI retention policy '{config.openai_retention_policy}' "
                f"may not be valid. Supported: {self.VALID_RETENTION_POLICIES}. "
                f"Please verify against latest OpenAI API documentation."
            )

    def optimize_request(
        self, request: Dict[str, Any], structure: CacheStructure
    ) -> Dict[str, Any]:
        """
        Add OpenAI-specific cache parameters

        OpenAI uses:
        - prompt_cache_key: Deterministic key for routing/cache matching
        - prompt_cache_retention: "in_memory" or "24h"
        """
        try:
            if not self.should_cache(structure):
                return request

            optimized = dict(request)

            # Generate or use provided cache key
            if self.config.openai_cache_key:
                cache_key = self.config.openai_cache_key
            else:
                cache_key = self._generate_cache_key(request)

            optimized["prompt_cache_key"] = cache_key
            optimized["prompt_cache_retention"] = self.config.openai_retention_policy

            return optimized
        except Exception:
            logger.exception("Error optimizing OpenAI request for caching")
            logger.warning("Falling back to non-cached request")
            return request

    def _generate_cache_key(self, request: Dict[str, Any]) -> str:
        """
        Generate deterministic cache key from request

        Uses hash of system prompt + model + key params to ensure consistency
        Caches results to avoid repeated hashing of identical requests.
        """
        key_components = []

        # System prompt (main static part)
        if "system" in request:
            key_components.append(str(request["system"]))

        # Model (important for routing)
        if "model" in request:
            key_components.append(request["model"])

        # Temperature and top_p (affect cache invalidation)
        if "temperature" in request:
            key_components.append(str(request["temperature"]))
        if "top_p" in request:
            key_components.append(str(request["top_p"]))

        # Tools if present
        if "tools" in request:
            key_components.append(str(request["tools"]))

        key_string = "|".join(key_components)

        # Check cache before hashing
        if key_string in self._cache_key_cache:
            return self._cache_key_cache[key_string]

        # Generate and cache the hash
        cache_key = hashlib.sha256(key_string.encode()).hexdigest()[: self.CACHE_KEY_LENGTH]
        self._cache_key_cache[key_string] = cache_key

        return cache_key

    def extract_cache_metrics(self, response: Any) -> CacheMetrics:
        """Extract cache metrics from OpenAI response"""
        try:
            usage = getattr(response, "usage", None)

            cache_read_tokens = 0

            if usage:
                prompt_tokens_details = getattr(usage, "prompt_tokens_details", None)
                if prompt_tokens_details:
                    cache_read_tokens = getattr(
                        prompt_tokens_details, "cached_tokens", 0
                    )

            cache_hit = cache_read_tokens > 0

            metrics = CacheMetrics(
                provider="openai",
                cache_hit=cache_hit,
                cache_read_tokens=cache_read_tokens,
                cache_write_tokens=0,  # OpenAI doesn't separate write tokens
                input_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
                output_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
            )

            return metrics
        except Exception:
            logger.exception("Error extracting OpenAI cache metrics")
            return CacheMetrics(
                provider="openai",
                cache_hit=False,
                cache_read_tokens=0,
                input_tokens=0,
                output_tokens=0,
            )
