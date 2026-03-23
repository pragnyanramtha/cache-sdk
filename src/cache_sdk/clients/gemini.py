"""Google Gemini client wrapper with caching support"""

import json
import logging
import hashlib
from datetime import datetime, timedelta

try:
    from google import genai
except ImportError:
    genai = None

try:
    import httpx
except ImportError:
    httpx = None

from cache_sdk.clients.base import BaseCacheClient
from cache_sdk.core.config import CacheConfig

logger = logging.getLogger(__name__)


class GeminiClient(BaseCacheClient):
    """
    Drop-in replacement for Google's genai.Client with prompt caching

    Note: Gemini requires explicit cache creation, so this wrapper
    manages caches transparently.

    Usage:
        from cache_sdk import GeminiClient
        client = GeminiClient(api_key="...")
        response = client.models.generate_content(...)  # Automatic caching!
    """

    CACHE_API_BASE = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, api_key: str = None, cache_config: CacheConfig = None, **kwargs):
        # Initialize cache config
        cache_config = cache_config or CacheConfig()

        # Extract cache-specific kwargs
        parent_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("cache_")}

        # Store API key for cache management
        self.api_key = api_key or ""
        self.model = kwargs.get("model", "gemini-2.0-flash")

        # Initialize Gemini client
        self._client = genai.Client(api_key=api_key, **parent_kwargs)

        # Initialize cache tracking
        BaseCacheClient.__init__(self, cache_config=cache_config)

        # Track created caches
        self._cache_ids = {}  # content_hash -> cache_id
        self._cache_timestamps = {}  # cache_id -> created_at

    def _get_provider_name(self) -> str:
        return "gemini"

    def _generate_content_hash(self, system: str, tools: list) -> str:
        """Generate deterministic hash for cache keying"""
        key_data = json.dumps(
            {"system": system, "tools": tools}, sort_keys=True, default=str
        )
        return hashlib.sha256(key_data.encode()).hexdigest()[:16]

    def _convert_ttl_to_seconds(self, ttl_str: str) -> str:
        """Convert TTL string to Gemini format (e.g., '1h' -> '3600s')"""
        if not ttl_str:
            return None

        # Remove any existing 's' suffix
        ttl_str = ttl_str.rstrip('s')

        # Parse and convert to seconds
        import re
        match = re.match(r'(\d+(?:\.\d+)?)\s*([smhd])', ttl_str)
        if not match:
            logger.warning(f"Invalid TTL format: {ttl_str}, skipping TTL")
            return None

        value, unit = float(match.group(1)), match.group(2)
        multipliers = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}
        seconds = int(value * multipliers.get(unit, 1))
        return f"{seconds}s"

    def _create_cache(self, system_instruction: str, tools: list = None) -> str:
        """
        Create an explicit cache on Gemini API

        Returns: cache_id for use in requests
        """
        if not httpx:
            logger.warning(
                "httpx not installed - cannot create Gemini caches. "
                "Install with: pip install httpx"
            )
            return None

        try:
            cache_request = {
                "model": f"models/{self.model}",
                "display_name": self.cache_config.gemini_cache_display_name
                or "cache_sdk_auto",
            }

            if system_instruction:
                cache_request["systemInstruction"] = {
                    "parts": [{"text": system_instruction}],
                    "role": "user"
                }

            if tools:
                cache_request["tools"] = tools

            # Set TTL (convert to seconds format: "3600s")
            if self.cache_config.gemini_cache_ttl:
                ttl_seconds = self._convert_ttl_to_seconds(self.cache_config.gemini_cache_ttl)
                if ttl_seconds:
                    cache_request["ttl"] = ttl_seconds

            # Make API request
            response = httpx.post(
                f"{self.CACHE_API_BASE}/cachedContents",
                params={"key": self.api_key},
                json=cache_request,
                headers={"Content-Type": "application/json"},
                timeout=30,
            )

            if response.status_code != 200:
                logger.error(
                    f"Failed to create Gemini cache: {response.status_code} - {response.text}"
                )
                return None

            cache_data = response.json()
            cache_id = cache_data.get("name", "")  # Format: "cachedContents/..."
            logger.info(f"Created Gemini cache: {cache_id}")
            return cache_id

        except Exception as e:
            logger.exception("Error creating Gemini cache")
            return None

    def _get_or_create_cache(self, system: str, tools: list) -> str:
        """Get existing cache or create new one"""
        content_hash = self._generate_content_hash(system, tools)

        # Check if cache already exists
        if content_hash in self._cache_ids:
            return self._cache_ids[content_hash]

        # Create new cache
        cache_id = self._create_cache(system, tools)
        if cache_id:
            self._cache_ids[content_hash] = cache_id
            self._cache_timestamps[cache_id] = datetime.now()
            return cache_id

        return None

    def __getattr__(self, name):
        """Delegate to Gemini client"""
        if name == "models":
            return ModelsProxy(self)
        return getattr(self._client, name)


class ModelsProxy:
    """Proxy for models attribute with cache management"""

    def __init__(self, client: GeminiClient):
        self.client = client
        self._models = client._client.models

    def generate_content(self, **kwargs):
        """Intercept generate_content with caching support"""
        try:
            # Create request
            request = dict(kwargs)

            # Optimize for caching
            optimized_request = self.client._optimize_request(request)

            # If cache metadata exists, create/reuse cache
            if "_cache_metadata" in optimized_request:
                cache_metadata = optimized_request.pop("_cache_metadata")

                # Extract system and tools for caching
                system = optimized_request.get("system", "")
                tools = optimized_request.get("tools")

                # Get or create cache
                cache_id = self.client._get_or_create_cache(system, tools)

                if cache_id:
                    # Use cached content
                    optimized_request["cached_content"] = cache_id
                    # Remove system/tools since they're in the cache
                    optimized_request.pop("system", None)
                    optimized_request.pop("tools", None)
                    logger.info(f"Using Gemini cache: {cache_id}")
                else:
                    logger.warning("Failed to create cache, proceeding without caching")

            # Call Gemini API
            response = self._models.generate_content(**optimized_request)

            # Record metrics
            self.client._record_metrics(response)

            return response
        except Exception as e:
            logger.exception("Error in Gemini generate_content")
            raise

    def __getattr__(self, name):
        """Delegate other methods"""
        return getattr(self._models, name)
