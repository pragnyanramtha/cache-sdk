# Cache SDK - Universal Prompt Caching

Reduce AI API costs by **40-90%** with automatic prompt caching across Claude, OpenAI, Gemini, and Groq.

**Just swap your imports - everything else works the same!**

```python
# Before
from anthropic import Anthropic

# After (just change the import!)
from cache_sdk import Anthropic

client = Anthropic(api_key="...")
response = client.messages.create(...)  # Automatic caching!
```

## 🎯 What It Does

Cache SDK analyzes your AI requests and intelligently applies provider-specific prompt caching strategies:

- **Automatic cache detection**: Identifies static vs. dynamic content
- **Provider optimization**: Uses each provider's native caching mechanism
- **Zero code changes**: Drop-in replacement for existing clients
- **Full transparency**: Optional metrics show cache hits and cost savings
- **Backward compatible**: 100% compatible with original SDKs

## 📊 Benefits

| Feature | Benefit |
|---------|---------|
| **Cost Reduction** | 40-90% lower API costs on repeated requests |
| **Latency Improvement** | Up to 80% faster responses with cached prefixes |
| **No Learning Curve** | Works exactly like your existing client |
| **Multi-provider** | Works with Claude, OpenAI, Gemini, Groq |
| **Async/Streaming** | Full support for async and streaming responses |

## 🚀 Quick Start

### Installation

```bash
uv pip install cache-sdk
```

### Basic Usage

```python
from cache_sdk import Anthropic

# Initialize client (just like normal, but cached!)
client = Anthropic(api_key="sk-...")

# Make requests exactly as you normally would
response = client.messages.create(
    model="claude-opus-4-6",
    max_tokens=1024,
    system="You are an expert programmer.",
    messages=[
        {"role": "user", "content": "What is Python?"}
    ]
)
```

### With Metrics

```python
from cache_sdk import Anthropic
from cache_sdk.metrics import get_metrics

client = Anthropic(api_key="sk-...")

# Make request
response = client.messages.create(...)

# View cache performance
metrics = get_metrics()
print(f"Cache hit: {metrics.cache_hit}")
print(f"Cached tokens: {metrics.cache_read_tokens}")
print(f"Cost savings: {metrics.cost_savings_percent(baseline_cost):.1f}%")
```

### Custom Configuration

```python
from cache_sdk import Anthropic, CacheConfig

# Aggressive caching strategy
config = CacheConfig.aggressive()

client = Anthropic(api_key="sk-...", cache_config=config)
```

## 🔗 Supported Providers

| Provider | Status | Features |
|----------|--------|----------|
| **Claude** | ✅ Supported | `cache_control`, 4 breakpoints, TTL (5m/1h) |
| **OpenAI** | ✅ Supported | `prompt_cache_key`, 24h retention |
| **Gemini** | ✅ Supported | Explicit caches, TTL management |
| **Groq** | ✅ Supported | Automatic prefix caching |

## 📚 Examples

### Async Example

```python
import asyncio
from cache_sdk import AsyncAnthropic

async def main():
    client = AsyncAnthropic(api_key="sk-...")
    response = await client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        system="You are helpful.",
        messages=[{"role": "user", "content": "Hello!"}]
    )
    print(response.content[0].text)

asyncio.run(main())
```

### Streaming Example

```python
from cache_sdk import Anthropic

client = Anthropic(api_key="sk-...")

with client.messages.stream(
    model="claude-opus-4-6",
    system="You are helpful.",
    messages=[{"role": "user", "content": "Tell me a story"}]
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
```

## 🛠️ Advanced Configuration

```python
from cache_sdk import Anthropic, CacheConfig

config = CacheConfig(
    # General settings
    enabled=True,
    strategy="auto",  # "auto", "aggressive", "conservative"
    min_cache_tokens=1024,
    enable_metrics=True,

    # Claude-specific
    claude_enabled=True,
    claude_cache_ttl="1h",  # Use 1-hour cache

    # OpenAI-specific
    openai_enabled=True,
    openai_retention_policy="24h",  # Extended retention

    # Gemini-specific
    gemini_enabled=True,

    # Groq-specific
    groq_auto_cache=True,
)

client = Anthropic(api_key="sk-...", cache_config=config)
```

## 📖 Documentation

- [Getting Started Guide](docs/getting_started.md)
- [API Reference](docs/api_reference.md)
- [Provider-Specific Guides](docs/provider_specific.md)
- [Performance Tuning](docs/performance_guide.md)
- [Troubleshooting](docs/troubleshooting.md)

## 🤔 How It Works

```
User Code
   ↓
Cache SDK (Intercepts Request)
   ├─ Analyze request structure
   ├─ Detect static vs. dynamic content
   └─ Apply provider-specific caching
   ↓
Provider API (Claude/OpenAI/Gemini/Groq)
   ├─ Cache hit? Use cached tokens (10% cost)
   └─ Cache miss? Process normally, cache for next time
   ↓
Response (100% identical to non-cached)
```

## 💾 Cache Hit Rate

Cache hit rate depends on your usage pattern:

| Scenario | Expected Hit Rate |
|----------|------------------|
| Single conversation, repeated queries | >85% |
| Multiple users, similar questions | 50-70% |
| Diverse workload | 20-40% |

All hit rates are in addition to provider's default behavior.

## 🔐 Privacy & Security

- Cache keys are provider-controlled hashes
- Your prompts are never stored by Cache SDK
- All caching respects provider's data retention policies
- Optional metrics are stored locally only

## 📦 Requirements

- Python 3.12+
- One or more provider API keys (Claude, OpenAI, Gemini, Groq)

## 🤝 Contributing

Contributions welcome! See [CONTRIBUTING.md](CONTRIBUTING.md)

## 📄 License

MIT License - see LICENSE file

## ⚠️ Status

**Alpha Release (v0.1.0)** - API may change before v1.0 release

## 🙋 Support

- 📖 [Documentation](https://docs.cache-sdk.dev)
- 🐛 [Issues](https://github.com/pragnyan/cache-sdk/issues)
- 💬 [Discussions](https://github.com/pragnyan/cache-sdk/discussions)

---

**Start saving on your AI API costs today!** 🚀
