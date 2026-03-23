"""Tests for cache strategies"""

import pytest
from cache_sdk.strategies.claude_strategy import ClaudeCacheStrategy
from cache_sdk.strategies.openai_strategy import OpenAICacheStrategy
from cache_sdk.strategies.gemini_strategy import GeminiCacheStrategy
from cache_sdk.strategies.groq_strategy import GroqCacheStrategy
from cache_sdk.core.config import CacheConfig
from cache_sdk.core.analyzer import CacheAnalyzer
from cache_sdk.core.structures import CacheStructure


@pytest.fixture
def config():
    return CacheConfig(min_cache_tokens=100)  # Lower threshold for testing


@pytest.fixture
def analyzer():
    return CacheAnalyzer(min_cache_tokens=100)


def test_claude_strategy_adds_cache_control(config):
    """Test Claude strategy adds cache_control"""
    strategy = ClaudeCacheStrategy(config)
    
    request = {
        "system": "You are helpful.",
        "messages": [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"},
            {"role": "user", "content": "How are you?"}
        ]
    }
    
    structure = CacheStructure()
    structure.cacheable_tokens = 500
    
    optimized = strategy.optimize_request(request, structure)
    
    # System should have cache control
    assert isinstance(optimized["system"], list)


def test_openai_strategy_adds_cache_key(config):
    """Test OpenAI strategy adds cache_key"""
    strategy = OpenAICacheStrategy(config)
    
    request = {
        "model": "gpt-4",
        "system": "You are helpful.",
        "messages": [{"role": "user", "content": "Hello"}]
    }
    
    structure = CacheStructure()
    structure.cacheable_tokens = 500
    
    optimized = strategy.optimize_request(request, structure)
    
    assert "prompt_cache_key" in optimized
    assert "prompt_cache_retention" in optimized


def test_gemini_strategy_adds_metadata(config):
    """Test Gemini strategy adds cache metadata"""
    strategy = GeminiCacheStrategy(config)
    
    request = {
        "contents": "Hello",
    }
    
    structure = CacheStructure()
    structure.cacheable_tokens = 500
    
    optimized = strategy.optimize_request(request, structure)
    
    assert "_cache_metadata" in optimized


def test_groq_strategy_no_modifications(config):
    """Test Groq strategy doesn't modify request"""
    strategy = GroqCacheStrategy(config)
    
    request = {
        "model": "mixtral",
        "messages": [{"role": "user", "content": "Hello"}]
    }
    
    structure = CacheStructure()
    structure.cacheable_tokens = 500
    
    optimized = strategy.optimize_request(request, structure)
    
    # Groq doesn't add any special cache parameters
    assert optimized == request


def test_strategy_respects_threshold(config):
    """Test strategies respect cache threshold"""
    strategy = ClaudeCacheStrategy(config)
    
    request = {"messages": [{"role": "user", "content": "Hi"}]}
    
    # Small structure
    structure = CacheStructure()
    structure.cacheable_tokens = 10  # Below threshold
    
    optimized = strategy.optimize_request(request, structure)
    
    # Should not be modified (request returned as-is)
    assert optimized == request


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
