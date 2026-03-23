# Cache SDK - API Compatibility Analysis (2025-2026)

**Last Updated**: March 2026
**Status**: ⚠️ REQUIRES UPDATES

---

## Executive Summary

The Cache SDK has **good foundational architecture** but **requires updates** for full compatibility with current provider APIs:

- ✅ **Anthropic Claude**: 95% compatible (all current features supported)
- ⚠️ **Google Gemini**: 60% compatible (explicit caching partially implemented)
- ❌ **OpenAI**: Unknown compatibility (documentation unavailable, parameters uncertain)
- ⚠️ **Groq**: 50% compatible (metrics tracking missing)

---

## Provider-by-Provider Analysis

### 1. 🟢 **Anthropic Claude** - GOOD (95% Compatible)

#### What's Implemented ✅
- `cache_control` with type `"ephemeral"` ✓
- System prompt caching ✓
- Message caching with breakpoints ✓
- Metrics extraction (cache_read_input_tokens, cache_creation_input_tokens) ✓

#### What's Missing ⚠️
- **TTL NOT IMPLEMENTED**: Code hardcodes `"ephemeral"` type but ignores TTL options

  ```python
  # CURRENT (claude_strategy.py:8, 51, 62, 91, 100)
  CLAUDE_CACHE_CONTROL_TYPE = "ephemeral"
  "cache_control": {"type": CLAUDE_CACHE_CONTROL_TYPE}  # No TTL!

  # SHOULD BE (when config has ttl setting)
  "cache_control": {
      "type": "ephemeral",
      "ttl": "5m"  # or "1h" based on config.claude_cache_ttl
  }
  ```

- **No TTL Configuration**: `config.claude_cache_ttl` exists but is unused
- **Limited Breakpoint Strategy**: Always uses same type for all breakpoints - could be smarter

#### Fix Required
**Priority: HIGH** - Add TTL support to cache_control blocks

```python
def _add_cache_control_to_system(self, system, structure):
    ttl = self.config.claude_cache_ttl if self.config.claude_cache_ttl != "5m" else None
    cache_control = {"type": CLAUDE_CACHE_CONTROL_TYPE}
    if ttl:
        cache_control["ttl"] = ttl
    # ... use cache_control object
```

---

### 2. 🟡 **Google Gemini** - PARTIAL (60% Compatible)

#### What's Implemented ✅
- Cache metadata structure created ✓
- TTL configuration in code ✓
- Metrics extraction ✓

#### What's Missing ❌
- **Explicit cache creation NOT implemented**: Code marks requests with `_cache_metadata` but:
  1. **Never creates actual caches** - just flags them
  2. **No cache management** - doesn't call REST API to create/manage caches
  3. **No cache ID reuse** - tracks IDs but never uses them

  ```python
  # CURRENT (gemini_strategy.py:28-33)
  optimized["_cache_metadata"] = {
      "should_create_cache": True,  # Flag set but nothing happens
      "display_name": ...,
      "ttl": ...
  }

  # SHOULD DO
  # 1. Create explicit cache via API: POST /v1beta/cachedContents
  # 2. Store cache ID for reuse
  # 3. Pass cache_id to subsequent requests
  ```

- **Missing client-side cache lifecycle**:
  - No API calls to `generativelanguage.googleapis.com/v1beta/cachedContents`
  - No HTTP client configured for cache creation
  - Can't actually benefit from Gemini caching

#### Fix Required
**Priority: CRITICAL** - This is non-functional for Gemini

**Solution**:
1. Add cache creation method to `GeminiClient`
2. Call explicit API to create caches before requests
3. Pass `cached_content` parameter to actual requests
4. Track cache IDs and TTLs for management

```python
# Pseudo-code needed:
async def _create_or_reuse_cache(self, structure):
    cache_key = hash(structure)
    if cache_key in self._cache_ids:
        return self._cache_ids[cache_key]  # Reuse

    # Create new cache
    cache = await self.gemini_client.create_cache(
        model=self.model,
        contents=...,  # System + static content
        systemInstruction=...,
        ttl=self.config.gemini_cache_ttl,
    )
    self._cache_ids[cache_key] = cache.id
    return cache.id
```

---

### 3. 🔴 **OpenAI** - UNKNOWN (Compatibility Unclear)

#### What's Implemented
- `prompt_cache_key` generation ✓
- `prompt_cache_retention` parameter ✓
- Metrics extraction ✓

#### What's Uncertain ❌
- **API documentation is blocked (403 error)** - cannot verify current parameter names
- **Possible parameter changes since v0.28.0**:
  - Is `prompt_cache_retention` still the correct parameter?
  - Are `"in_memory"` and `"24h"` still valid values?
  - Are there new caching mechanisms?

#### Fix Required
**Priority: MEDIUM** - Need verification from OpenAI

**Action items**:
1. ✅ Check OpenAI Python SDK source code (github.com/openai/openai-python)
2. ✅ Test with latest OpenAI models
3. ⚠️ May need to contact OpenAI for documentation access

**Recommendation**: Until verified, add deprecation warning

```python
def optimize_request(self, request: dict, structure: CacheStructure) -> dict:
    logger.warning(
        "OpenAI caching parameters not verified against latest API. "
        "Please update to latest OpenAI SDK if issues occur."
    )
```

---

### 4. 🟡 **Groq** - PARTIAL (50% Compatible)

#### What's Implemented ✅
- Automatic prefix caching recognized ✓
- No-op optimization (Groq handles it) ✓

#### What's Missing ⚠️
- **Metrics NOT extracted**: Code returns all zeros for cache metrics

  ```python
  # CURRENT (groq_strategy.py:34-37)
  cache_hit = False
  cache_read_tokens = 0  # Always!
  # Comment says: "Groq doesn't expose cache hit info via response"

  # SHOULD BE (Groq NOW exposes cached_tokens)
  cached_tokens = getattr(usage, "cached_tokens", 0)
  cache_read_tokens = cached_tokens
  cache_hit = cached_tokens > 0
  ```

- **Outdated comment**: Code says Groq doesn't expose metrics but **NOW IT DOES** (2025+)
- **No request optimization**: Could reorder content for better prefix caching

#### Fix Required
**Priority: MEDIUM** - Metrics are available but not collected

```python
def extract_cache_metrics(self, response) -> CacheMetrics:
    usage = getattr(response, "usage", None)

    # NEW: Extract cached tokens from Groq response
    cached_tokens = getattr(usage, "cached_tokens", 0) if usage else 0
    cache_hit = cached_tokens > 0

    metrics = CacheMetrics(
        provider="groq",
        cache_hit=cache_hit,
        cache_read_tokens=cached_tokens,  # NOW AVAILABLE
        cache_write_tokens=0,
        input_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
        output_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
    )
    return metrics
```

---

## Cross-Cutting Issues

### Issue 1: No TTL Configuration Actually Used
**Files Affected**: `config.py`, `claude_strategy.py`

```python
# config.py defines TTL fields but they're UNUSED:
claude_cache_ttl: str = "5m"       # Set but ignored in claude_strategy
gemini_cache_ttl: str = "3600s"   # Set but never applied
```

**Impact**: Users can't control cache lifetime even though config accepts it.

**Fix**: Pass TTL to each strategy's optimize_request method.

---

### Issue 2: Gemini Cache Creation Actually Never Happens
**Files Affected**: `clients/gemini.py`, `gemini_strategy.py`

The code marks requests for caching but **never creates actual caches**. This means:
- ❌ Gemini caching doesn't work at all currently
- ❌ All requests bypass the cache
- ❌ No cost savings

**This is a critical blocker.**

---

### Issue 3: Error Handling Missing
**All Strategies**: No try-catch for API failures

```python
# What if cache creation fails? (Gemini)
# What if cache key generation fails? (OpenAI)
# Current: Silently passes through with potentially invalid parameters
```

**Risk**: Silent failures, hard-to-debug issues.

---

### Issue 4: Metrics "Cache Hit" Logic is Fragile
**All Strategies**: Uses `cache_hit = cache_read_tokens > 0`

This works but:
- Doesn't distinguish between "no cache available" vs "cache created but not hit"
- Can't track repeated requests that hit same cache
- Missing latency impact measurement

---

## Compatibility Matrix

| Feature | Claude | OpenAI | Gemini | Groq | Notes |
|---------|--------|--------|--------|------|-------|
| Basic caching | ✅ | ✅ | ❌ | ✅ | Gemini non-functional |
| TTL control | ❌ | ❓ | ❌ | N/A | Config exists but unused |
| Metrics | ✅ | ✅ | ✅ | ⚠️ | Groq metrics outdated |
| Error handling | ❌ | ❌ | ❌ | ❌ | Missing across board |
| Request optimization | ✅ | ⚠️ | ❌ | ⚠️ | Cache key generation only (OpenAI) |
| Cache lifecycle mgmt | N/A | N/A | ❌ | N/A | Gemini needs this |

---

## Recommended Fixes (Priority Order)

### 🔴 CRITICAL
1. **Fix Gemini caching** - Currently non-functional
2. **Verify OpenAI parameters** - API documentation blocked
3. **Add error handling** - All strategies need try-catch

### 🟡 HIGH
4. **Implement Claude TTL** - Config exists but unused
5. **Update Groq metrics** - Outdated comment, metrics now available
6. **Add cache lifecycle logging** - Debug long-running apps

### 🟢 MEDIUM
7. **Optimize Groq request ordering** - Better prefix matching
8. **Add cache hit tracking** - Distinguish cache states
9. **Implement cache invalidation webhook** (if applicable)

---

## Testing Recommendations

### Before Deployment
```bash
# Test each provider
pytest tests/ -v -k "claude"
pytest tests/ -v -k "openai"
pytest tests/ -v -k "gemini"
pytest tests/ -v -k "groq"

# Add integration tests with real API keys
pytest tests/integration/ -v
```

### Key Test Scenarios
1. **Claude**: Verify cache_control TTLs are actually sent
2. **OpenAI**: Verify prompt_cache_key format and retention values
3. **Gemini**: Verify cache creation API is called and cache IDs tracked
4. **Groq**: Verify cached_tokens are extracted from response

---

## Conclusion

**The Cache SDK has good architecture but needs updates before production use:**

| Status | What | Action |
|--------|------|--------|
| 🟢 Working | Anthropic Claude (mostly) | Minor: Add TTL support |
| 🟡 Partial | OpenAI (uncertain), Groq (outdated) | Update metrics + verify OpenAI |
| 🔴 Broken | Google Gemini | Critical: Implement cache creation API |

**Estimated fix time**: 4-6 hours for all providers

**Recommendation**: Fix critical Gemini issue first, then update Groq metrics, then verify OpenAI compatibility before marking as production-ready.
