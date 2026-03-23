"""Metrics collection and tracking"""

from cache_sdk.core.structures import CacheMetrics, CacheStatistics
from collections import defaultdict, deque
from typing import Optional


class MetricsCollector:
    """Collects and aggregates cache metrics with bounded memory usage"""

    DEFAULT_MAX_ENTRIES = 10000  # Keep last 10k metrics

    def __init__(self, max_entries: Optional[int] = None):
        self.max_entries = max_entries or self.DEFAULT_MAX_ENTRIES
        # Use deque with maxlen for automatic FIFO eviction
        self.metrics: deque[CacheMetrics] = deque(maxlen=self.max_entries)
        self.stats = CacheStatistics()
        self.provider_counts = defaultdict(int)

    def record(self, metrics: CacheMetrics):
        """Record a cache metric (old metrics evicted when list reaches max_entries)"""
        self.metrics.append(metrics)

        # Update aggregated stats
        self.stats.total_requests += 1
        if metrics.cache_hit:
            self.stats.cache_hits += 1

        self.stats.total_read_tokens += metrics.cache_read_tokens
        self.stats.total_write_tokens += metrics.cache_write_tokens
        self.stats.total_input_tokens += metrics.input_tokens
        self.stats.total_output_tokens += metrics.output_tokens

        # Update provider-specific stats
        provider = metrics.provider
        self.provider_counts[provider] += 1

    def get_stats(self) -> CacheStatistics:
        """Get aggregated statistics"""
        return self.stats

    def get_metrics(self) -> list[CacheMetrics]:
        """Get all recorded metrics as a list"""
        return list(self.metrics)

    def get_latest_metric(self) -> CacheMetrics | None:
        """Get the most recent metric"""
        return self.metrics[-1] if self.metrics else None

    def reset(self):
        """Reset all metrics"""
        self.metrics.clear()
        self.stats = CacheStatistics()
        self.provider_counts.clear()

    def summary(self) -> dict:
        """Get a summary of metrics"""
        return {
            "total_requests": self.stats.total_requests,
            "cache_hits": self.stats.cache_hits,
            "cache_hit_rate_percent": self.stats.cache_hit_rate,
            "total_cached_tokens": self.stats.total_read_tokens + self.stats.total_write_tokens,
            "total_input_tokens": self.stats.total_input_tokens,
            "total_output_tokens": self.stats.total_output_tokens,
        }


# Global metrics collector (session-level)
_global_collector = MetricsCollector()


def get_global_collector() -> MetricsCollector:
    """Get the global metrics collector"""
    return _global_collector


def get_metrics() -> dict:
    """Get global metrics summary"""
    return _global_collector.summary()


def reset_metrics():
    """Reset global metrics"""
    _global_collector.reset()
