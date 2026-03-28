"""Base client classes for cache-aware wrapper clients"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Awaitable, Callable

from cache_sdk.core.analyzer import CacheAnalyzer
from cache_sdk.core.config import CacheConfig
from cache_sdk.metrics.collector import MetricsCollector
from cache_sdk.strategies import CacheStrategy, get_strategy


class CacheClientMixin:
    """Mixin for shared cache logic between sync and async clients"""

    cache_config: CacheConfig
    analyzer: CacheAnalyzer
    metrics_collector: MetricsCollector
    provider: str
    _current_strategy: CacheStrategy | None
    _strategy_cache: dict[str, CacheStrategy]

    def _init_strategy_cache(self) -> None:
        self._strategy_cache = {}
        self._current_strategy = None

    def _get_strategy(self) -> CacheStrategy:
        """Get or create provider strategy (reused across calls)."""
        key = self.provider.lower()
        if not hasattr(self, "_strategy_cache"):
            self._init_strategy_cache()
        if key not in self._strategy_cache:
            self._strategy_cache[key] = get_strategy(self.provider, self.cache_config)
        return self._strategy_cache[key]

    def _optimize_request(self, request: dict[str, Any]) -> dict[str, Any]:
        """Apply cache optimization to request"""
        if not self.cache_config.enabled:
            return request

        # Analyze request structure
        structure = self.analyzer.analyze(request, provider=self.provider)

        # Get provider-specific strategy
        strategy = self._get_strategy()

        # Optimize request
        optimized = strategy.optimize_request(request, structure)

        # Store strategy for metric extraction later
        self._current_strategy = strategy

        return optimized

    def _record_metrics(self, response: Any) -> None:
        """Record cache metrics from response"""
        if self.cache_config.enable_metrics and hasattr(self, "_current_strategy"):
            strategy = self._current_strategy
            metrics = strategy.extract_cache_metrics(response)
            self.metrics_collector.record(metrics)

    def _execute_cached(
        self, create_fn: Callable[..., Any], request_kwargs: dict[str, Any]
    ) -> Any:
        """Optimize request, execute sync call, and record metrics."""
        optimized_request = self._optimize_request(dict(request_kwargs))
        response = create_fn(**optimized_request)
        self._record_metrics(response)
        return response

    async def _execute_cached_async(
        self, create_fn: Callable[..., Awaitable[Any]], request_kwargs: dict[str, Any]
    ) -> Any:
        """Optimize request, execute async call, and record metrics."""
        optimized_request = self._optimize_request(dict(request_kwargs))
        response = await create_fn(**optimized_request)
        self._record_metrics(response)
        return response


class BaseCacheClient(CacheClientMixin, ABC):
    """Base class for synchronous cache-aware clients"""

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        self.cache_config = cache_config or CacheConfig()
        self.analyzer = CacheAnalyzer(min_cache_tokens=self.cache_config.min_cache_tokens)
        self.metrics_collector = MetricsCollector()
        self.provider = self._get_provider_name()
        self._init_strategy_cache()

        # Store client init args for potential reinitialization
        self._client_args = args
        self._client_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

    @abstractmethod
    def _get_provider_name(self) -> str:
        """Return the provider name (e.g., 'claude', 'openai')"""
        pass


class BaseAsyncCacheClient(CacheClientMixin, ABC):
    """Base class for async cache-aware clients"""

    def __init__(self, *args, cache_config: CacheConfig = None, **kwargs):
        self.cache_config = cache_config or CacheConfig()
        self.analyzer = CacheAnalyzer(min_cache_tokens=self.cache_config.min_cache_tokens)
        self.metrics_collector = MetricsCollector()
        self.provider = self._get_provider_name()
        self._init_strategy_cache()

        # Store client init args
        self._client_args = args
        self._client_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

    @abstractmethod
    def _get_provider_name(self) -> str:
        """Return the provider name (e.g., 'claude', 'openai')"""
        pass
