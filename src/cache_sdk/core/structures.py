"""Core data structures for cache analysis and metrics"""

from dataclasses import dataclass, field
from typing import Optional, Any
from enum import Enum


class ContentType(Enum):
    """Types of content in a cache request"""

    SYSTEM = "system"
    TOOL = "tool"
    EXAMPLE = "example"
    MESSAGE = "message"
    USER = "user"


class CacheRegionType(Enum):
    """Different regions identified in a request"""

    STATIC = "static"  # Unchanged across requests
    STABLE = "stable"  # Changed infrequently
    DYNAMIC = "dynamic"  # Changes every request


@dataclass
class CacheRegion:
    """Represents a cacheable region in a request"""

    type: CacheRegionType
    content_type: ContentType
    start_token: int
    end_token: int
    content: str
    priority: int = 0  # 0=low, 1=medium, 2=high

    @property
    def token_count(self) -> int:
        return self.end_token - self.start_token


@dataclass
class CacheStructure:
    """Analysis of cacheable regions in a request"""

    regions: list[CacheRegion] = field(default_factory=list)
    total_tokens: int = 0
    cacheable_tokens: int = 0
    provider: str = "unknown"

    @property
    def cache_ratio(self) -> float:
        """Percentage of tokens that can be cached"""
        if self.total_tokens == 0:
            return 0.0
        return self.cacheable_tokens / self.total_tokens

    def get_regions_by_type(self, region_type: CacheRegionType) -> list[CacheRegion]:
        """Filter regions by type"""
        return [r for r in self.regions if r.type == region_type]

    def get_regions_by_content_type(
        self, content_type: ContentType
    ) -> list[CacheRegion]:
        """Filter regions by content type"""
        return [r for r in self.regions if r.content_type == content_type]


@dataclass
class CacheMetrics:
    """Metrics about cache performance"""

    provider: str
    cache_hit: bool
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    cost_usd: Optional[float] = None
    timestamp: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_cache_tokens(self) -> int:
        return self.cache_read_tokens + self.cache_write_tokens

    @property
    def non_cached_input_tokens(self) -> int:
        return self.input_tokens

    def cost_savings_percent(self, non_cached_cost_usd: float) -> float:
        """Calculate cost savings percentage vs non-cached"""
        if non_cached_cost_usd == 0:
            return 0.0
        if self.cost_usd is None:
            return 0.0
        return ((non_cached_cost_usd - self.cost_usd) / non_cached_cost_usd) * 100


@dataclass
class CacheStatistics:
    """Aggregated cache statistics across multiple requests"""

    total_requests: int = 0
    cache_hits: int = 0
    total_read_tokens: int = 0
    total_write_tokens: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost_usd: float = 0.0
    total_latency_ms: float = 0.0
    provider_stats: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def cache_hit_rate(self) -> float:
        """Cache hit rate as percentage"""
        if self.total_requests == 0:
            return 0.0
        return (self.cache_hits / self.total_requests) * 100

    @property
    def avg_latency_ms(self) -> float:
        """Average latency per request in milliseconds"""
        if self.total_requests == 0:
            return 0.0
        return self.total_latency_ms / self.total_requests

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "total_requests": self.total_requests,
            "cache_hits": self.cache_hits,
            "cache_hit_rate_percent": self.cache_hit_rate,
            "total_read_tokens": self.total_read_tokens,
            "total_write_tokens": self.total_write_tokens,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_cost_usd": self.total_cost_usd,
            "provider_stats": self.provider_stats,
        }
