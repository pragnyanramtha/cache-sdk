"""Basic example using Claude with automatic caching"""

from cache_sdk import Anthropic, get_metrics


def main():
    """Example: Basic Claude usage with caching"""
    
    # Initialize client (just swap the import!)
    client = Anthropic(api_key="your-api-key-here")
    
    # System prompt (will be cached across requests)
    system_prompt = """You are an expert software engineer.
    Answer questions about Python, JavaScript, and system design.
    Be concise but thorough."""
    
    # First request (cache write)
    print("Making first request...")
    response1 = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        system=system_prompt,
        messages=[
            {"role": "user", "content": "What are the benefits of caching?"}
        ]
    )
    print("Response 1:", response1.content[0].text[:100], "...\n")
    
    # Second request with same system prompt (cache hit!)
    print("Making second request (should hit cache)...")
    response2 = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        system=system_prompt,
        messages=[
            {"role": "user", "content": "What are the benefits of async/await?"}
        ]
    )
    print("Response 2:", response2.content[0].text[:100], "...\n")
    
    # View metrics
    print("=== Cache Metrics ===")
    metrics = get_metrics()
    print(f"Total requests: {metrics['total_requests']}")
    print(f"Cache hits: {metrics['cache_hits']}")
    print(f"Cache hit rate: {metrics['cache_hit_rate_percent']:.1f}%")
    print(f"Total cached tokens: {metrics['total_cached_tokens']}")


if __name__ == "__main__":
    main()
