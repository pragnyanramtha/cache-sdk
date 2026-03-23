"""Example using async clients with caching"""

import asyncio
from cache_sdk import AsyncAnthropic, CacheConfig, get_metrics


async def main():
    """Example: Async Claude with caching"""
    
    # Initialize async client
    client = AsyncAnthropic(api_key="your-api-key-here")
    
    system_prompt = "You are a helpful Python expert."
    
    # Make concurrent requests
    print("Making concurrent requests...")
    
    tasks = [
        client.messages.create(
            model="claude-opus-4-6",
            max_tokens=500,
            system=system_prompt,
            messages=[{"role": "user", "content": f"Question {i}"}]
        )
        for i in range(3)
    ]
    
    responses = await asyncio.gather(*tasks)
    
    for i, response in enumerate(responses):
        print(f"Response {i+1}: {response.content[0].text[:50]}...")
    
    # View metrics
    print("\n=== Cache Metrics ===")
    metrics = get_metrics()
    print(f"Total requests: {metrics['total_requests']}")
    print(f"Cache hit rate: {metrics['cache_hit_rate_percent']:.1f}%")


if __name__ == "__main__":
    asyncio.run(main())
