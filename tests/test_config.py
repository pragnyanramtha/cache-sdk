"""Tests for CacheConfig"""

import pytest
from cache_sdk.core.config import CacheConfig


def test_config_defaults():
    """Test default configuration"""
    config = CacheConfig()
    
    assert config.enabled is True
    assert config.strategy == "auto"
    assert config.min_cache_tokens == 1024
    assert config.enable_metrics is True


def test_config_aggressive():
    """Test aggressive configuration"""
    config = CacheConfig.aggressive()
    
    assert config.strategy == "aggressive"
    assert config.min_cache_tokens == 512
    assert config.claude_breakpoint_count == 4
    assert config.openai_retention_policy == "24h"


def test_config_conservative():
    """Test conservative configuration"""
    config = CacheConfig.conservative()
    
    assert config.strategy == "conservative"
    assert config.min_cache_tokens == 2048
    assert config.claude_breakpoint_count == 1
    assert config.openai_retention_policy == "in_memory"


def test_config_disabled():
    """Test disabled configuration"""
    config = CacheConfig.disabled()
    
    assert config.enabled is False


def test_is_provider_enabled():
    """Test provider enabled check"""
    config = CacheConfig()
    
    assert config.is_provider_enabled("claude") is True
    assert config.is_provider_enabled("anthropic") is True
    assert config.is_provider_enabled("openai") is True
    assert config.is_provider_enabled("gemini") is True
    assert config.is_provider_enabled("google") is True
    assert config.is_provider_enabled("groq") is True
    assert config.is_provider_enabled("unknown") is False


def test_get_provider_ttl():
    """Test getting provider TTL"""
    config = CacheConfig()
    config.claude_cache_ttl = "1h"
    config.gemini_cache_ttl = "7200s"
    
    assert config.get_provider_ttl("claude") == "1h"
    assert config.get_provider_ttl("gemini") == "7200s"


def test_custom_config():
    """Test custom configuration"""
    config = CacheConfig(
        strategy="custom",
        min_cache_tokens=2000,
        cache_ttl="10m",
        enable_metrics=False
    )
    
    assert config.strategy == "custom"
    assert config.min_cache_tokens == 2000
    assert config.cache_ttl == "10m"
    assert config.enable_metrics is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
