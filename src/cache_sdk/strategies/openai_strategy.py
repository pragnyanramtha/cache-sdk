"""OpenAI-specific caching strategy"""

import hashlib
from cache_sdk.strategies.base import CacheStrategy
from cache_sdk.core.structures import CacheStructure, CacheMetrics
from cache_sdk.core.config import CacheConfig


class OpenAICacheStrategy(CacheStrategy):
    """Implements caching for OpenAI API using prompt_cache_key and retention policy"""

    def __init__(self, config: CacheConfig):
        super().__init__(config)
        self._cache_key_cache = {}  # Local cache of generated cache keys

    def optimize_request(self, request: dict, structure: CacheStructure) -> dict:
        """
        Add OpenAI-specific cache parameters

        OpenAI uses:
        - prompt_cache_key: Deterministic key for routing/cache matching
        - prompt_cache_retention: "in_memory" or "24h"
        """
        if not self.should_cache(structure):
            return request

        optimized = dict(request)

        # Generate or use provided cache key
        if self.config.openai_cache_key:
            cache_key = self.config.openai_cache_key
        else:
            cache_key = self._generate_cache_key(request)

        optimized["prompt_cache_key"] = cache_key

        # Set retention policy
        optimized["prompt_cache_retention"] = self.config.openai_retention_policy

        return optimized

    def _generate_cache_key(self, request: dict) -> str:
        """
        Generate deterministic cache key from request

        Uses hash of system prompt + model + key params to ensure consistency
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
        cache_key = hashlib.sha256(key_string.encode()).hexdigest()[:16]

        return cache_key

    def extract_cache_metrics(self, response) -> CacheMetrics:
        """Extract cache metrics from OpenAI response"""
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
