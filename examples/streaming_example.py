"""Example using streaming with caching"""

from cache_sdk import Anthropic, get_metrics


def main():
    """Example: Streaming response with cache metrics"""
    
    client = Anthropic(api_key="your-api-key-here")
    
    system_prompt = "You are a creative writing assistant."
    
    print("Streaming response (with caching)...\n")
    print("-" * 50)
    
    # Stream response - caching still applies to the prompt!
    with client.messages.stream(
        model="claude-opus-4-6",
        system=system_prompt,
        messages=[
            {"role": "user", "content": "Write a short poem about caching"}
        ],
        max_tokens=1024
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
    
    print("\n" + "-" * 50)
    
    # Metrics are still collected even for streams!
    print("\n=== Metrics ===")
    metrics = get_metrics()
    print(f"Cache hit: {metrics['cache_hits'] > 0}")
    print(f"Total input tokens: {metrics['total_input_tokens']}")


if __name__ == "__main__":
    main()
