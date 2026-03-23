"""Configuration for cache strategies"""

from dataclasses import dataclass, field
from typing import Literal, Optional


@dataclass
class CacheConfig:
    """Configuration for cache behavior across all providers"""

    enabled: bool = True
    strategy: Literal["auto", "aggressive", "conservative"] = "auto"
    min_cache_tokens: int = 1024  # Minimum tokens before caching
    cache_ttl: str = "5m"  # Time-to-live for cache (e.g., "5m", "1h")
    enable_metrics: bool = True
    enable_debug_logging: bool = False

    # Provider-specific settings
    claude_enabled: bool = True
    claude_breakpoint_count: int = 4
    claude_cache_ttl: str = "5m"  # Can be "5m" or "1h"

    openai_enabled: bool = True
    openai_retention_policy: Literal["in_memory", "24h"] = "in_memory"
    openai_cache_key: Optional[str] = None

    gemini_enabled: bool = True
    gemini_cache_display_name: Optional[str] = None
    gemini_cache_ttl: str = "3600s"  # Gemini uses seconds

    groq_enabled: bool = True
    groq_auto_cache: bool = True

    # Advanced settings
    analyze_only: bool = False  # If True, analyze but don't apply cache
    optimization_level: Literal["low", "medium", "high"] = "medium"
    max_cache_entries: int = 100  # Max cache entries per provider

    def is_provider_enabled(self, provider: str) -> bool:
        """Check if a provider has caching enabled"""
        provider_lower = provider.lower()
        if provider_lower == "claude" or provider_lower == "anthropic":
            return self.claude_enabled
        elif provider_lower == "openai":
            return self.openai_enabled
        elif provider_lower == "gemini" or provider_lower == "google":
            return self.gemini_enabled
        elif provider_lower == "groq":
            return self.groq_enabled
        return False

    def get_provider_ttl(self, provider: str) -> str:
        """Get TTL for a specific provider"""
        provider_lower = provider.lower()
        if provider_lower == "claude" or provider_lower == "anthropic":
            return self.claude_cache_ttl
        elif provider_lower == "gemini" or provider_lower == "google":
            return self.gemini_cache_ttl
        return self.cache_ttl

    @classmethod
    def aggressive(cls) -> "CacheConfig":
        """Aggressive caching strategy"""
        return cls(
            strategy="aggressive",
            min_cache_tokens=512,
            optimization_level="high",
            claude_breakpoint_count=4,
            openai_retention_policy="24h",
        )

    @classmethod
    def conservative(cls) -> "CacheConfig":
        """Conservative caching strategy"""
        return cls(
            strategy="conservative",
            min_cache_tokens=2048,
            optimization_level="low",
            claude_breakpoint_count=1,
            openai_retention_policy="in_memory",
        )

    @classmethod
    def disabled(cls) -> "CacheConfig":
        """Disable all caching"""
        return cls(enabled=False)
