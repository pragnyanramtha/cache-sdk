"""Basic example using OpenAI with automatic caching"""

from cache_sdk import OpenAI, CacheConfig, get_metrics


def main():
    """Example: Basic OpenAI usage with caching"""
    
    # Option 1: Default caching
    client = OpenAI(api_key="your-api-key-here")
    
    # Option 2: Custom config (e.g., extended retention)
    config = CacheConfig(
        openai_retention_policy="24h",  # Keep cache for 24 hours
        openai_cache_key="my_project_v1",  # Custom cache key
    )
    client = OpenAI(api_key="your-api-key-here", cache_config=config)
    
    system_prompt = """You are a helpful assistant specializing in:
    - Python development
    - Web development
    - System design
    
    Provide clear, concise answers with examples."""
    
    # First request
    print("Request 1 (cache write)...")
    response1 = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "Explain REST APIs"}
        ],
        max_tokens=500
    )
    print("Response 1:", response1.choices[0].message.content[:100], "...\n")
    
    # Second request (cache hit expected)
    print("Request 2 (cache hit expected)...")
    response2 = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "Explain GraphQL"}
        ],
        max_tokens=500
    )
    print("Response 2:", response2.choices[0].message.content[:100], "...\n")
    
    # Show metrics
    print("=== Cache Statistics ===")
    metrics = get_metrics()
    for key, value in metrics.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
