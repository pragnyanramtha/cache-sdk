"""Tests for metrics collection"""

import pytest
from cache_sdk.metrics.collector import MetricsCollector
from cache_sdk.core.structures import CacheMetrics


@pytest.fixture
def collector():
    return MetricsCollector()


def test_record_metric(collector):
    """Test recording a metric"""
    metric = CacheMetrics(
        provider="claude",
        cache_hit=True,
        cache_read_tokens=500,
        input_tokens=600,
        output_tokens=100
    )
    
    collector.record(metric)
    
    assert len(collector.metrics) == 1
    assert collector.stats.total_requests == 1
    assert collector.stats.cache_hits == 1


def test_multiple_metrics(collector):
    """Test recording multiple metrics"""
    for i in range(3):
        metric = CacheMetrics(
            provider="claude",
            cache_hit=(i % 2 == 0),  # Alternating hits/misses
            cache_read_tokens=500 if (i % 2 == 0) else 0,
            input_tokens=600,
            output_tokens=100
        )
        collector.record(metric)
    
    assert len(collector.metrics) == 3
    assert collector.stats.total_requests == 3
    assert collector.stats.cache_hits == 2


def test_cache_hit_rate(collector):
    """Test cache hit rate calculation"""
    # 2 hits, 1 miss
    for hit in [True, True, False]:
        metric = CacheMetrics(
            provider="claude",
            cache_hit=hit,
            input_tokens=100,
            output_tokens=50
        )
        collector.record(metric)
    
    stats = collector.get_stats()
    hit_rate = stats.cache_hit_rate
    
    assert hit_rate == pytest.approx(66.67, rel=0.1)


def test_token_aggregation(collector):
    """Test token aggregation"""
    metrics = [
        CacheMetrics(provider="claude", cache_hit=True, input_tokens=100, output_tokens=50),
        CacheMetrics(provider="claude", cache_hit=True, input_tokens=150, output_tokens=75),
        CacheMetrics(provider="openai", cache_hit=False, input_tokens=200, output_tokens=100),
    ]
    
    for m in metrics:
        collector.record(m)
    
    stats = collector.get_stats()
    
    assert stats.total_input_tokens == 450
    assert stats.total_output_tokens == 225


def test_reset(collector):
    """Test metrics reset"""
    metric = CacheMetrics(provider="claude", cache_hit=True)
    collector.record(metric)
    
    assert len(collector.metrics) == 1
    
    collector.reset()
    
    assert len(collector.metrics) == 0
    assert collector.stats.total_requests == 0


def test_summary(collector):
    """Test metrics summary"""
    for i in range(5):
        metric = CacheMetrics(
            provider="claude",
            cache_hit=(i % 2 == 0),
            input_tokens=100,
            output_tokens=50
        )
        collector.record(metric)
    
    summary = collector.summary()
    
    assert summary["total_requests"] == 5
    assert summary["cache_hits"] == 3
    assert summary["cache_hit_rate_percent"] == 60


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
