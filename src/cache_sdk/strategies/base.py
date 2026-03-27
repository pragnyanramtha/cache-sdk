"""Base class for cache strategies"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict

from cache_sdk.core.config import CacheConfig
from cache_sdk.core.structures import CacheMetrics, CacheStructure


class CacheStrategy(ABC):
    """Abstract base class for provider-specific caching strategies"""

    def __init__(self, config: CacheConfig):
        self.config = config

    @abstractmethod
    def optimize_request(
        self, request: Dict[str, Any], structure: CacheStructure
    ) -> Dict[str, Any]:
        """
        Modify request with provider-specific cache parameters

        Args:
            request: The original request dict
            structure: Analysis of cacheable regions

        Returns:
            Modified request dict with cache parameters
        """
        pass

    @abstractmethod
    def extract_cache_metrics(self, response: Any) -> CacheMetrics:
        """
        Extract cache hit/miss information from response

        Args:
            response: The provider's response object

        Returns:
            CacheMetrics with cache performance data
        """
        pass

    def should_cache(self, structure: CacheStructure) -> bool:
        """Determine if request meets caching criteria"""
        if not self.config.enabled:
            return False
        return structure.cacheable_tokens >= self.config.min_cache_tokens

    def get_optimization_level(self) -> int:
        """Get optimization level as int (0=low, 1=medium, 2=high)"""
        levels = {"low": 0, "medium": 1, "high": 2}
        return levels.get(self.config.optimization_level, 1)
