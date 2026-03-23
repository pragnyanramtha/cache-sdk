# Cache SDK - Recommended Fixes

This file contains specific code changes needed to fix compatibility issues.

---

## FIX #1: Add Claude TTL Support [EASY - 1-2 hours]

**File**: `src/cache_sdk/strategies/claude_strategy.py`

**Problem**: TTL configuration in `config.claude_cache_ttl` is completely ignored.

**Current Code**:
```python
CLAUDE_CACHE_CONTROL_TYPE = "ephemeral"

def _add_cache_control_to_system(self, system, structure):
    # ...
    "cache_control": {"type": CLAUDE_CACHE_CONTROL_TYPE}  # Missing TTL
```

**Fixed Code**:
```python
CLAUDE_CACHE_CONTROL_TYPE = "ephemeral"

def _add_cache_control_to_system(self, system, structure):
    # Build cache_control with optional TTL
    cache_control = {"type": CLAUDE_CACHE_CONTROL_TYPE}

    # Add TTL if not default (5m)
    if self.config.claude_cache_ttl and self.config.claude_cache_ttl != "5m":
        cache_control["ttl"] = self.config.claude_cache_ttl

    # Now use cache_control object in all places:
    return [{"type": "text", "text": system, "cache_control": cache_control}]
```

**Apply to both**: system prompt and message content blocks.

---

## FIX #2: Update Groq Metrics [EASY - 30 minutes]

**File**: `src/cache_sdk/strategies/groq_strategy.py`

**Problem**: Hardcoded to return zeros for cache metrics. Groq NOW exposes `cached_tokens`.

**Current Code**:
```python
def extract_cache_metrics(self, response) -> CacheMetrics:
    """Extract cache metrics from Groq response"""
    # Groq may expose cache info via usage field in future versions
    usage = getattr(response, "usage", None)

    # For now, Groq doesn't expose cache hit info via response
    # This is a limitation of their current API
    cache_hit = False
    cache_read_tokens = 0  # Always zero!
```

**Fixed Code**:
```python
def extract_cache_metrics(self, response) -> CacheMetrics:
    """Extract cache metrics from Groq response"""
    usage = getattr(response, "usage", None)

    # Groq now exposes cached_tokens in the usage object
    cache_read_tokens = 0
    if usage:
        # Check for cached_tokens field (available in Groq API 2025+)
        cache_read_tokens = getattr(usage, "cached_tokens", 0)

    cache_hit = cache_read_tokens > 0

    metrics = CacheMetrics(
        provider="groq",
        cache_hit=cache_hit,
        cache_read_tokens=cache_read_tokens,  # Now properly extracted
        cache_write_tokens=0,
        input_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
        output_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
    )

    return metrics
```

---

## FIX #3: Verify OpenAI Parameters [MEDIUM - 2-3 hours]

**File**: `src/cache_sdk/strategies/openai_strategy.py`

**Problem**: Cannot verify parameter names and values work with current OpenAI API.

**Recommended Approach**:

```python
# Add at top of file
import logging
logger = logging.getLogger(__name__)

class OpenAICacheStrategy(CacheStrategy):
    """Implements caching for OpenAI API using prompt_cache_key and retention policy"""

    # Add validation for retention policy
    VALID_RETENTION_POLICIES = {"in_memory", "24h"}

    def __init__(self, config: CacheConfig):
        super().__init__(config)
        self._cache_key_cache = {}

        # Validate retention policy
        if config.openai_retention_policy not in self.VALID_RETENTION_POLICIES:
            logger.warning(
                f"OpenAI retention policy '{config.openai_retention_policy}' "
                f"may not be valid. Supported: {self.VALID_RETENTION_POLICIES}"
            )

    def optimize_request(self, request: dict, structure: CacheStructure) -> dict:
        """Add OpenAI-specific cache parameters"""
        if not self.should_cache(structure):
            return request

        try:
            optimized = dict(request)

            # Generate or use provided cache key
            if self.config.openai_cache_key:
                cache_key = self.config.openai_cache_key
            else:
                cache_key = self._generate_cache_key(request)

            optimized["prompt_cache_key"] = cache_key
            optimized["prompt_cache_retention"] = self.config.openai_retention_policy

            return optimized
        except Exception as e:
            logger.error(f"Failed to optimize OpenAI request for caching: {e}")
            return request  # Return unoptimized request on error
```

**Testing Required**:
```bash
# Test with OpenAI API to verify parameters are accepted
import os
from cache_sdk import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
response = client.chat.completions.create(
    model="gpt-4-turbo",
    messages=[{"role": "user", "content": "Test"}],
    # Cache SDK should add these automatically:
    # prompt_cache_key=...,
    # prompt_cache_retention=...
)
```

---

## FIX #4: Implement Gemini Caching [HARD - 4-6 hours] ⚠️ CRITICAL

**File**: `src/cache_sdk/clients/gemini.py`

**Problem**: Cache lifecycle never created. All requests bypass cache.

**Current Implementation (non-functional)**:
```python
def optimize_request(self, request):
    optimized["_cache_metadata"] = {
        "should_create_cache": True,  # Has no effect - nothing happens
        "display_name": ...,
        "ttl": ...,
    }
    return optimized  # But cache is never actually created!
```

**What Needs to Change**:

1. **Create cache before first request**
2. **Reuse cache ID for subsequent requests**
3. **Handle cache lifecycle (expiration, deletion)**

**Pseudo-Code Solution**:

```python
import httpx
import json
from datetime import datetime, timedelta

class GeminiClient:
    def __init__(self, model, api_key):
        self.model = model
        self.api_key = api_key
        # Base URL for cache management
        self.cache_api_base = "https://generativelanguage.googleapis.com/v1beta"
        self._cache_ids = {}  # Track caches for reuse
        self._cache_timestamps = {}  # Track when created for rotation

    async def _get_or_create_cache(self, structure, system_content, tools):
        """Get existing cache or create new one"""
        # Generate cache key from content hash
        cache_key = self._generate_cache_key(system_content, tools)

        # Check if cache already exists and not expired
        if cache_key in self._cache_ids:
            cache_id = self._cache_ids[cache_key]
            # Verify cache still exists (don't assume it does)
            if await self._verify_cache_exists(cache_id):
                return cache_id

        # Create new cache
        cache = await self._create_cache_api(
            model=f"models/{self.model}",
            systemInstruction=system_content,
            tools=tools,
            ttl=self.config.gemini_cache_ttl,
        )

        self._cache_ids[cache_key] = cache.id
        self._cache_timestamps[cache.id] = datetime.now()
        return cache.id

    async def _create_cache_api(self, **kwargs):
        """Call Gemini API to create explicit cache"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.cache_api_base}/cachedContents",
                params={"key": self.api_key},
                json=kwargs,
                headers={"Content-Type": "application/json"},
            )

            if response.status_code != 201:
                raise Exception(f"Cache creation failed: {response.text}")

            return response.json()  # Returns cache object with ID

    async def _verify_cache_exists(self, cache_id):
        """Check if cache still exists"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.cache_api_base}/cachedContents/{cache_id}",
                params={"key": self.api_key},
            )
            return response.status_code == 200

    async def messages_create(self, **kwargs):
        """Override to use cache if available"""
        optimized = self._optimize_request(kwargs)

        # If cache metadata exists, create/reuse cache
        if "_cache_metadata" in optimized:
            cache_metadata = optimized.pop("_cache_metadata")

            # Get or create cache for system + tools
            cache_id = await self._get_or_create_cache(
                structure=...,
                system_content=optimized.get("system"),
                tools=optimized.get("tools"),
            )

            # Use cached_content in request instead of re-sending data
            optimized["cached_content"] = cache_id
            # Remove system/tools since they're in cache
            optimized.pop("system", None)
            optimized.pop("tools", None)

        # Call actual API with cache
        return await super().messages.create(**optimized)
```

**Key Changes Needed**:
1. Add httpx for HTTP requests
2. Implement cache creation API calls
3. Track cache IDs and reuse them
4. Error handling for cache operations
5. Integration tests with real Gemini API

---

## FIX #5: Add Global Error Handling [MEDIUM - 2-3 hours]

**File**: All strategy files

**Problem**: No try-catch blocks. Silent failures pass through bad parameters.

**Add to all strategies**:

```python
import logging
logger = logging.getLogger(__name__)

class *CacheStrategy(CacheStrategy):
    def optimize_request(self, request: dict, structure: CacheStructure) -> dict:
        """Add error handling wrapper"""
        try:
            if not self.should_cache(structure):
                return request

            # ... existing implementation ...

        except Exception as e:
            logger.exception(f"Error optimizing request for {self.provider} caching")
            logger.warning(f"Falling back to non-cached request")
            return request  # Return original request on error

    def extract_cache_metrics(self, response) -> CacheMetrics:
        """Add error handling for metrics extraction"""
        try:
            # ... existing implementation ...
            return metrics
        except Exception as e:
            logger.exception(f"Error extracting cache metrics from {self.provider}")
            # Return zero metrics on error
            return CacheMetrics(
                provider=self.provider,
                cache_hit=False,
                cache_read_tokens=0,
                input_tokens=0,
                output_tokens=0,
            )
```

---

## Priority Implementation Order

### Week 1
1. ✅ **Easy fixes** (30 min + 1-2 hours):
   - Fix Groq metrics extraction
   - Add Claude TTL support

### Week 2
2. ⚠️ **Medium priority** (2-3 hours):
   - Verify OpenAI compatibility
   - Add error handling globally

### Week 3
3. 🔴 **Critical** (4-6 hours):
   - Implement Gemini cache creation API
   - Add integration tests

---

## Testing Each Fix

### Test Groq Metrics
```python
def test_groq_metrics_extraction():
    """Verify cached_tokens are extracted"""
    from cache_sdk.strategies.groq_strategy import GroqCacheStrategy

    # Mock response with cached_tokens
    mock_response = Mock()
    mock_response.usage.cached_tokens = 500
    mock_response.usage.prompt_tokens = 1000

    strategy = GroqCacheStrategy(CacheConfig())
    metrics = strategy.extract_cache_metrics(mock_response)

    assert metrics.cache_read_tokens == 500
    assert metrics.cache_hit is True
```

### Test Claude TTL
```python
def test_claude_ttl_in_cache_control():
    """Verify TTL is included in cache_control"""
    config = CacheConfig(claude_cache_ttl="1h")
    strategy = ClaudeCacheStrategy(config)

    request = {"system": "You are helpful"}
    structure = CacheStructure()
    optimized = strategy.optimize_request(request, structure)

    # Check TTL is in cache_control
    assert optimized["system"][0]["cache_control"]["ttl"] == "1h"
```

### Test Gemini Cache Creation
```python
@pytest.mark.asyncio
async def test_gemini_cache_creation():
    """Verify cache API is called"""
    client = GeminiClient(api_key="test", model="gemini-2.0-flash")

    cache_id = await client._get_or_create_cache(
        structure=CacheStructure(),
        system_content="You are helpful",
        tools=[]
    )

    assert cache_id is not None
    assert cache_id in client._cache_ids.values()
```

---

## Deployment Checklist

Before releasing:
- [ ] All tests pass (23/23 current tests)
- [ ] New tests added for each fix
- [ ] Integration tests run with real API keys
- [ ] Gemini caching tested end-to-end
- [ ] Error handling tested
- [ ] Documentation updated with any API changes
- [ ] CHANGELOG updated
- [ ] Version bumped (minor for new features, patch for fixes)

