"""Base client classes for cache-aware wrapper clients"""

import time
from abc import ABC, abstractmethod
from cache_sdk.core.analyzer import CacheAnalyzer
from cache_sdk.core.config import CacheConfig
from cache_sdk.strategies import get_strategy
from cache_sdk.core.structures import CacheMetrics
from cache_sdk.metrics.collector import MetricsCollector


class BaseCacheClient(ABC):
    """Base class for synchronous cache-aware clients"""

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        self.cache_config = cache_config or CacheConfig()
        self.analyzer = CacheAnalyzer(min_cache_tokens=self.cache_config.min_cache_tokens)
        self.metrics_collector = MetricsCollector()
        self.provider = self._get_provider_name()
        
        # Store client init args for potential reinitialization
        self._client_args = args
        self._client_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

    @abstractmethod
    def _get_provider_name(self) -> str:
        """Return the provider name (e.g., 'claude', 'openai')"""
        pass

    @abstractmethod
    def _create_request(self, **kwargs) -> dict:
        """Convert kwargs to provider-specific request format"""
        pass

    def _optimize_request(self, request: dict) -> dict:
        """Apply cache optimization to request"""
        if not self.cache_config.enabled:
            return request

        # Analyze request structure
        structure = self.analyzer.analyze(request, provider=self.provider)

        # Get provider-specific strategy
        strategy = get_strategy(self.provider, self.cache_config)

        # Optimize request
        optimized = strategy.optimize_request(request, structure)

        # Store strategy for metric extraction later
        self._current_strategy = strategy

        return optimized

    def _record_metrics(self, response):
        """Record cache metrics from response"""
        if self.cache_config.enable_metrics and hasattr(self, "_current_strategy"):
            strategy = self._current_strategy
            metrics = strategy.extract_cache_metrics(response)
            self.metrics_collector.record(metrics)


class BaseAsyncCacheClient(ABC):
    """Base class for async cache-aware clients"""

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        self.cache_config = cache_config or CacheConfig()
        self.analyzer = CacheAnalyzer(min_cache_tokens=self.cache_config.min_cache_tokens)
        self.metrics_collector = MetricsCollector()
        self.provider = self._get_provider_name()

        # Store client init args
        self._client_args = args
        self._client_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

    @abstractmethod
    def _get_provider_name(self) -> str:
        """Return the provider name (e.g., 'claude', 'openai')"""
        pass

    @abstractmethod
    async def _create_request(self, **kwargs) -> dict:
        """Convert kwargs to provider-specific request format"""
        pass

    def _optimize_request(self, request: dict) -> dict:
        """Apply cache optimization to request"""
        if not self.cache_config.enabled:
            return request

        # Analyze request structure
        structure = self.analyzer.analyze(request, provider=self.provider)

        # Get provider-specific strategy
        strategy = get_strategy(self.provider, self.cache_config)

        # Optimize request
        optimized = strategy.optimize_request(request, structure)

        # Store strategy for metric extraction later
        self._current_strategy = strategy

        return optimized

    def _record_metrics(self, response):
        """Record cache metrics from response"""
        if self.cache_config.enable_metrics and hasattr(self, "_current_strategy"):
            strategy = self._current_strategy
            metrics = strategy.extract_cache_metrics(response)
            self.metrics_collector.record(metrics)
