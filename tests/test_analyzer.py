"""Tests for CacheAnalyzer"""

import pytest
from cache_sdk.core.analyzer import CacheAnalyzer
from cache_sdk.core.structures import CacheRegionType, ContentType
from cache_sdk.utils.helpers import estimate_tokens


@pytest.fixture
def analyzer():
    return CacheAnalyzer(min_cache_tokens=1024)


def test_analyze_system_prompt(analyzer):
    """Test analyzing system prompt"""
    request = {
        "system": "You are a helpful assistant.",
        "messages": [{"role": "user", "content": "Hello"}]
    }

    structure = analyzer.analyze(request)

    assert structure.total_tokens > 0
    assert len(structure.regions) > 0
    
    system_regions = structure.get_regions_by_content_type(ContentType.SYSTEM)
    assert len(system_regions) > 0


def test_analyze_messages(analyzer):
    """Test analyzing messages"""
    request = {
        "messages": [
            {"role": "user", "content": "What is AI?"},
            {"role": "assistant", "content": "AI is..."},
            {"role": "user", "content": "Tell me more"}
        ]
    }

    structure = analyzer.analyze(request)

    assert structure.total_tokens > 0
    
    msg_regions = structure.get_regions_by_content_type(ContentType.MESSAGE)
    assert len(msg_regions) > 0
    
    # Last message should be dynamic
    user_regions = structure.get_regions_by_content_type(ContentType.USER)
    assert len(user_regions) > 0


def test_should_cache_threshold(analyzer):
    """Test cache threshold check"""
    # Small request
    small_request = {"messages": [{"role": "user", "content": "Hi"}]}
    small_structure = analyzer.analyze(small_request)
    
    should_cache = analyzer.should_cache(small_structure)
    assert should_cache is False  # Too small
    
    # Large request (need ~4096+ chars for 1024+ tokens)
    large_request = {
        "system": "You are an expert. " * 250,  # 20*250=5000 chars / 4 = 1250 tokens
        "messages": [{"role": "user", "content": "Hello"}]
    }
    large_structure = analyzer.analyze(large_request)
    
    should_cache = analyzer.should_cache(large_structure)
    assert should_cache is True  # Large enough


def test_cache_ratio(analyzer):
    """Test cache ratio calculation"""
    request = {
        "system": "System prompt " * 50,
        "messages": [
            {"role": "user", "content": "Message A " * 30},
            {"role": "assistant", "content": "Response " * 20},
            {"role": "user", "content": "Final message"}
        ]
    }
    
    structure = analyzer.analyze(request)
    
    assert 0 <= structure.cache_ratio <= 1
    assert structure.cache_ratio > 0  # Has some cacheable content


def test_token_estimation():
    """Test token count estimation"""
    # Each 4 chars ≈ 1 token
    text = "Hello world"  # 11 chars ≈ 3 tokens
    tokens = estimate_tokens(text)

    assert tokens >= 1
    assert tokens <= 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
