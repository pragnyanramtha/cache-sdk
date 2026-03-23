"""Advanced configuration examples"""

from cache_sdk import Anthropic, OpenAI, CacheConfig, get_metrics


def example_claude_aggressive():
    """Example: Aggressive caching for Claude"""
    
    # Use aggressive strategy (cache more aggressively)
    config = CacheConfig.aggressive()
    
    client = Anthropic(api_key="sk-...", cache_config=config)
    
    response = client.messages.create(
        model="claude-opus-4-6",
        system="You are helpful.",
        messages=[{"role": "user", "content": "Hello"}]
    )
    
    return response


def example_openai_extended_retention():
    """Example: OpenAI with 24-hour cache retention"""
    
    config = CacheConfig(
        openai_retention_policy="24h",  # Keep cache for 24 hours
        min_cache_tokens=512,  # Lower threshold
    )
    
    client = OpenAI(api_key="sk-...", cache_config=config)
    
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Hello"}
        ]
    )
    
    return response


def example_custom_ttl():
    """Example: Custom cache TTL for Claude"""
    
    config = CacheConfig(
        claude_cache_ttl="1h",  # Cache for 1 hour instead of default 5m
        claude_breakpoint_count=4,  # Use all 4 breakpoints
    )
    
    client = Anthropic(api_key="sk-...", cache_config=config)
    
    response = client.messages.create(
        model="claude-opus-4-6",
        system="System prompt",
        messages=[{"role": "user", "content": "Query"}]
    )
    
    return response


def example_metrics_tracking():
    """Example: Tracking metrics across requests"""
    
    client = Anthropic(api_key="sk-...")
    
    # Make multiple requests
    for i in range(5):
        response = client.messages.create(
            model="claude-opus-4-6",
            system="You are helpful.",  # Same system = cache hit
            messages=[{"role": "user", "content": f"Question {i}"}]
        )
    
    # Get metrics
    metrics = get_metrics()
    
    print("=== Session Metrics ===")
    print(f"Total requests: {metrics['total_requests']}")
    print(f"Cache hits: {metrics['cache_hits']}")
    print(f"Hit rate: {metrics['cache_hit_rate_percent']:.1f}%")
    print(f"Cached tokens: {metrics['total_cached_tokens']}")


def example_disabled_caching():
    """Example: Disable caching for specific use cases"""
    
    config = CacheConfig(enabled=False)
    
    client = Anthropic(api_key="sk-...", cache_config=config)
    
    response = client.messages.create(
        model="claude-opus-4-6",
        system="You are helpful.",
        messages=[{"role": "user", "content": "Hello"}]
    )
    
    return response


if __name__ == "__main__":
    print("Configuration examples created. Customize as needed!")
