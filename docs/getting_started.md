# Getting Started with Cache SDK

## Installation

```bash
uv pip install cache-sdk
# or
pip install cache-sdk
```

## Quick Start (2 Minutes)

### 1️⃣ Import from Cache SDK instead of provider

**Before:**
```python
from anthropic import Anthropic
```

**After:**
```python
from cache_sdk import Anthropic  # 🎉 That's it!
```

### 2️⃣ Use it exactly the same way

```python
# Initialize client (identical API)
client = Anthropic(api_key="sk-...")

# Make requests (automatic caching!)
response = client.messages.create(
    model="claude-opus-4-6",
    system="You are helpful.",
    messages=[{"role": "user", "content": "What is Python?"}]
)

print(response.content[0].text)
```

### 3️⃣ (Optional) Check cache metrics

```python
from cache_sdk import get_metrics

metrics = get_metrics()
print(f"Cache hit: {metrics['cache_hits'] > 0}")
print(f"Hit rate: {metrics['cache_hit_rate_percent']:.1f}%")
```

## Supported Providers

| Provider | Import | Example |
|----------|--------|---------|
| Claude | `from cache_sdk import Anthropic` | See `examples/basic_claude.py` |
| OpenAI | `from cache_sdk import OpenAI` | See `examples/basic_openai.py` |
| Gemini | `from cache_sdk import GeminiClient` | Coming soon |
| Groq | `from cache_sdk import GroqClient` | Coming soon |

## Common Scenarios

### Scenario 1: Same questions, different users
```python
# System prompt is cached across all requests
system = "You are a Python expert."

for user_query in queries:
    response = client.messages.create(
        model="claude-opus-4-6",
        system=system,  # ← Cached!
        messages=[{"role": "user", "content": user_query}]
    )
```

**Result:** ✅ System prompt cached after first request
**Savings:** 90% cheaper for system prompt tokens

### Scenario 2: Building a conversational chatbot
```python
# Store conversation
conversation_history = []

while True:
    user_input = input("You: ")
    conversation_history.append({"role": "user", "content": user_input})
    
    response = client.messages.create(
        model="claude-opus-4-6",
        system="You are a helpful chatbot.",
        messages=conversation_history  # ← Earlier messages cached!
    )
    
    conversation_history.append({
        "role": "assistant",
        "content": response.content[0].text
    })
```

**Result:** ✅ Full conversation history cached incrementally
**Savings:** 50-70% cheaper as conversation grows

### Scenario 3: Document analysis
```python
# Long document (will be cached)
document = open("large_document.txt").read()

# Multiple different questions on same document
questions = [
    "What are the key points?",
    "Who are the stakeholders?",
    "What's the timeline?",
]

for question in questions:
    response = client.messages.create(
        model="claude-opus-4-6",
        messages=[
            {"role": "user", "content": f"{document}\n\nQuestion: {question}"}
        ]
    )
    print(response.content[0].text)
```

**Result:** ✅ Document cached after first request
**Savings:** 80%+ cheaper for subsequent questions

## Configuration

### Default Behavior (No Config Needed)
```python
client = Anthropic(api_key="...")  # Uses CacheConfig() defaults
```

### Custom Configuration
```python
from cache_sdk import CacheConfig

config = CacheConfig(
    strategy="aggressive",  # Cache more aggressively
    cache_ttl="1h",  # Cache for 1 hour
    enable_metrics=True,  # Track metrics
)

client = Anthropic(api_key="...", cache_config=config)
```

### Preset Strategies
```python
# Aggressive: Cache more, even smaller requests
config = CacheConfig.aggressive()

# Conservative: Cache only large, repeated content  
config = CacheConfig.conservative()

# Disabled: Turn off caching
config = CacheConfig.disabled()
```

## Metrics & Monitoring

### Get session metrics
```python
from cache_sdk import get_metrics

# After making requests...
metrics = get_metrics()

print(f"Total requests: {metrics['total_requests']}")
print(f"Cache hits: {metrics['cache_hits']}")
print(f"Hit rate: {metrics['cache_hit_rate_percent']:.1f}%")
print(f"Cached tokens: {metrics['total_cached_tokens']}")
```

### Reset metrics
```python
from cache_sdk import reset_metrics

reset_metrics()  # Clear all metrics
```

## Async Support

```python
import asyncio
from cache_sdk import AsyncAnthropic

async def main():
    client = AsyncAnthropic(api_key="...")
    
    response = await client.messages.create(
        model="claude-opus-4-6",
        system="You are helpful.",
        messages=[{"role": "user", "content": "Hi"}]
    )
    print(response.content[0].text)

asyncio.run(main())
```

## Streaming Support

```python
client = Anthropic(api_key="...")

with client.messages.stream(
    model="claude-opus-4-6",
    system="You are helpful.",
    messages=[{"role": "user", "content": "Tell me a story"}]
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)

# Metrics still collected for streamed requests!
```

## Troubleshooting

### Metrics show 0% cache hits
- Cache hits require identical prompts (prefix matching)
- First request always misses (cache populated)
- Try making the same request twice
- Ensure static content is at the beginning

### Getting high latency?
- First request takes longer (cache creation)
- Subsequent requests should be faster
- Enable metrics to verify cache hits

### Not seeing cost savings?
- Ensure your system prompt/context is reused
- Smaller requests may not benefit (minimum token requirement)
- Try aggressive strategy for more caching

## Best Practices

1. **Place static content first**
   ```python
   client.messages.create(
       system="Static instructions",      # ← Put first
       messages=[
           {"role": "user", "content": "Variable query"}  # ← Put last
       ]
   )
   ```

2. **Reuse clients** for better cache hit rates
   ```python
   client = Anthropic(api_key="...")
   
   for item in batch:
       response = client.messages.create(...)  # Same client = better cache!
   ```

3. **Use conversation history** naturally
   ```python
   # Old messages are cached automatically
   messages.append({"role": "user", "content": new_query})
   response = client.messages.create(..., messages=messages)
   ```

4. **Monitor metrics** to verify caching
   ```python
   metrics = get_metrics()
   assert metrics['cache_hit_rate_percent'] > 50
   ```

## Next Steps

- See [examples/](../examples/) for more use cases
- Read [API Reference](api_reference.md) for full documentation
- Check [Provider Specific](provider_specific.md) for provider details
