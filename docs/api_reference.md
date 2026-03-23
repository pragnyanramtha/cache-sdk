# API Reference

## Client Classes

### Anthropic / AsyncAnthropic

Drop-in replacements for Anthropic's clients with caching.

```python
from cache_sdk import Anthropic, AsyncAnthropic

# Sync
client = Anthropic(api_key="sk-...", cache_config=config)
response = client.messages.create(...)

# Async
client = AsyncAnthropic(api_key="sk-...")
response = await client.messages.create(...)
```

**Supported methods:**
- `messages.create(**kwargs)` - Create message
- `messages.stream(**kwargs)` - Stream message
- All parent Anthropic client methods

---

### OpenAI / AsyncOpenAI

Drop-in replacements for OpenAI's clients with caching.

```python
from cache_sdk import OpenAI, AsyncOpenAI

# Sync
client = OpenAI(api_key="sk-...", cache_config=config)
response = client.chat.completions.create(...)

# Async
client = AsyncOpenAI(api_key="sk-...")
response = await client.chat.completions.create(...)
```

**Supported methods:**
- `chat.completions.create(**kwargs)` - Create completion
- All parent OpenAI client methods

---

### GeminiClient

Client for Google's Gemini API with caching support.

```python
from cache_sdk import GeminiClient

client = GeminiClient(api_key="...", cache_config=config)
response = client.models.generate_content(...)
```

---

### GroqClient / GroqAsyncClient

Clients for Groq API with automatic caching.

```python
from cache_sdk import GroqClient, GroqAsyncClient

# Sync
client = GroqClient(api_key="sk-...", cache_config=config)
response = client.chat.completions.create(...)

# Async
client = GroqAsyncClient(api_key="sk-...")
response = await client.chat.completions.create(...)
```

---

## CacheConfig

Configuration class for controlling cache behavior.

### Attributes

```python
CacheConfig(
    # General settings
    enabled: bool = True                    # Enable/disable caching
    strategy: str = "auto"                  # "auto", "aggressive", "conservative"
    min_cache_tokens: int = 1024            # Minimum tokens to cache
    cache_ttl: str = "5m"                   # Cache time-to-live
    enable_metrics: bool = True             # Track cache metrics
    enable_debug_logging: bool = False      # Debug logging
    
    # Provider-specific settings
    claude_enabled: bool = True
    claude_breakpoint_count: int = 4        # 1-4 cache breakpoints
    claude_cache_ttl: str = "5m"            # "5m" or "1h"
    
    openai_enabled: bool = True
    openai_retention_policy: str = "in_memory"  # "in_memory" or "24h"
    openai_cache_key: str = None            # Optional custom cache key
    
    gemini_enabled: bool = True
    gemini_cache_display_name: str = None
    gemini_cache_ttl: str = "3600s"         # Seconds
    
    groq_enabled: bool = True
    groq_auto_cache: bool = True
    
    # Advanced
    analyze_only: bool = False              # Analyze but don't cache
    optimization_level: str = "medium"      # "low", "medium", "high"
    max_cache_entries: int = 100            # Max entries per provider
)
```

### Methods

```python
config = CacheConfig()

# Check if provider is enabled
config.is_provider_enabled("claude")  # → True

# Get provider-specific TTL
config.get_provider_ttl("claude")  # → "5m"

# Preset configurations
CacheConfig.aggressive()    # Max caching
CacheConfig.conservative()  # Min caching
CacheConfig.disabled()      # No caching
```

---

## Metrics

### get_metrics()

Get summary of cache metrics for the session.

```python
from cache_sdk import get_metrics

metrics = get_metrics()
# {
#     "total_requests": 5,
#     "cache_hits": 3,
#     "cache_hit_rate_percent": 60.0,
#     "total_cached_tokens": 1500,
#     "total_input_tokens": 5000,
#     "total_output_tokens": 1200,
# }
```

### reset_metrics()

Clear all collected metrics.

```python
from cache_sdk import reset_metrics

reset_metrics()
```

### MetricsCollector

Lower-level metrics collection.

```python
from cache_sdk.metrics import MetricsCollector, get_global_collector

collector = MetricsCollector()
collector.record(metrics)
collector.get_stats()
collector.reset()

# Or use global collector
global_collector = get_global_collector()
```

---

## Core Classes

### CacheStructure

Result of analyzing a request for cacheable regions.

```python
from cache_sdk.core.structures import CacheStructure, CacheRegionType

structure.regions              # List of CacheRegion
structure.total_tokens         # Total tokens in request
structure.cacheable_tokens     # Tokens that can be cached
structure.cache_ratio          # Cacheable / total
structure.provider             # Provider name

# Methods
structure.get_regions_by_type(CacheRegionType.STATIC)
structure.get_regions_by_content_type(ContentType.SYSTEM)
```

### CacheAnalyzer

Analyzes requests to identify cacheable regions.

```python
from cache_sdk.core.analyzer import CacheAnalyzer

analyzer = CacheAnalyzer(min_cache_tokens=1024)

request = {"system": "...", "messages": [...]}
structure = analyzer.analyze(request, provider="claude")

should_cache = analyzer.should_cache(structure)
```

### CacheMetrics

Metrics from a single cache operation.

```python
from cache_sdk.core.structures import CacheMetrics

metrics = CacheMetrics(
    provider="claude",
    cache_hit=True,
    cache_read_tokens=500,
    cache_write_tokens=100,
    input_tokens=600,
    output_tokens=150,
    latency_ms=150.0,
)

metrics.total_cache_tokens          # 600
metrics.cost_savings_percent(1.50)  # Percent saved vs baseline
```

---

## Utilities

### estimate_tokens

Estimate token count from text.

```python
from cache_sdk.utils import estimate_tokens

tokens = estimate_tokens("Hello world")  # → ~3
```

### format_duration

Format seconds to human-readable string.

```python
from cache_sdk.utils import format_duration

format_duration(0.5)    # → "500ms"
format_duration(65)     # → "1.1m"
```

### format_bytes

Format bytes to human-readable string.

```python
from cache_sdk.utils import format_bytes

format_bytes(1024)      # → "1.0KB"
```

### hash_string / hash_request

Generate hashes for cache keys.

```python
from cache_sdk.utils import hash_string, hash_request

hash_string("prompt", truncate=16)
hash_request({"model": "gpt-4"}, truncate=16)
```

---

## Environment Variables

```bash
# Enable debug logging
CACHE_SDK_DEBUG=true

# Set logging level
CACHE_SDK_LOG_LEVEL=DEBUG
```

---

## Exceptions

All provider exceptions pass through unchanged. No new exceptions are added by Cache SDK.

```python
from anthropic import APIConnectionError, RateLimitError

try:
    response = client.messages.create(...)
except RateLimitError:
    # Handle rate limit (same as without Cache SDK)
    pass
```

---

## Full Example

```python
from cache_sdk import Anthropic, CacheConfig
from cache_sdk.utils import format_duration
from cache_sdk import get_metrics

# Configure
config = CacheConfig(
    strategy="aggressive",
    claude_cache_ttl="1h",
    enable_metrics=True,
)

# Create client
client = Anthropic(api_key="sk-...", cache_config=config)

# Use it
response = client.messages.create(
    model="claude-opus-4-6",
    system="You are helpful.",
    messages=[{"role": "user", "content": "Hi"}]
)

# Check metrics
metrics = get_metrics()
print(f"Hit rate: {metrics['cache_hit_rate_percent']:.1f}%")
print(f"Cached tokens: {metrics['total_cached_tokens']}")
```
