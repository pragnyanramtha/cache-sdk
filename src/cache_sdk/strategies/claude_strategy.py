"""Claude-specific caching strategy"""

import logging
from typing import Any, Dict, List

from cache_sdk.core.config import CacheConfig
from cache_sdk.core.structures import CacheMetrics, CacheStructure
from cache_sdk.strategies.base import CacheStrategy

logger = logging.getLogger(__name__)

# Claude API constants
CLAUDE_CACHE_CONTROL_TYPE = "ephemeral"


class ClaudeCacheStrategy(CacheStrategy):
    """Implements caching for Anthropic's Claude API using cache_control

    Two caching modes available (as of Feb 2026):

    1. EXPLICIT BREAKPOINTS (Current Implementation)
       - Place cache_control on individual content blocks
       - Max 4 breakpoints per request
       - Full control over cache placement

    2. AUTOMATIC MODE (New)
       - Add cache_control at request top-level
       - Claude automatically applies to last cacheable block
       - Simpler but less control

    Cache Isolation:
    - Per-workspace (not org-level) - Feb 2026 update
    - Different workspaces in same org have separate caches

    Min Tokens by Model:
    - Claude Opus 4.6/4.5: 4096
    - Claude Sonnet 4.6: 2048
    - Claude Sonnet 4.5+: 1024
    - Claude Haiku 4.5: 4096
    - Claude Haiku 3.5: 2048

    TTL Options:
    - "5m" (default, if no ttl specified)
    - "1h" (requires explicit ttl field)
    """

    def __init__(self, config: CacheConfig):
        super().__init__(config)

    def optimize_request(
        self, request: Dict[str, Any], structure: CacheStructure
    ) -> Dict[str, Any]:
        """
        Add cache_control directives to Claude request

        Implements EXPLICIT BREAKPOINT mode:
        - Places cache_control on individual content blocks
        - Supports up to 4 cache breakpoints per request
        - Applies TTL if configured (5m default, 1h available)

        Future: Could add support for AUTOMATIC mode (top-level cache_control)
        """
        try:
            if not self.should_cache(structure):
                return request

            # Clone request to avoid modifying original
            optimized = dict(request)

            # Process system prompt
            if "system" in request:
                optimized["system"] = self._add_cache_control_to_system(
                    request["system"], structure
                )

            # Process messages
            if "messages" in request:
                optimized["messages"] = self._add_cache_control_to_messages(
                    request["messages"], structure
                )

            return optimized
        except Exception:
            logger.exception("Error optimizing Claude request for caching")
            logger.warning("Falling back to non-cached request")
            return request

    def _add_cache_control_to_system(self, system: Any, structure: CacheStructure):
        """Add cache_control to system prompt"""
        # Build cache_control with optional TTL
        cache_control = {"type": CLAUDE_CACHE_CONTROL_TYPE}
        if self.config.claude_cache_ttl and self.config.claude_cache_ttl != "5m":
            cache_control["ttl"] = self.config.claude_cache_ttl

        if isinstance(system, str):
            # Simple string system prompt
            return [
                {
                    "type": "text",
                    "text": system,
                    "cache_control": cache_control,
                }
            ]
        elif isinstance(system, list):
            # System prompt is already a list of content blocks
            result = []
            for idx, block in enumerate(system):
                if isinstance(block, dict):
                    # Add cache control to text blocks
                    if block.get("type") == "text":
                        block_copy = dict(block)
                        block_copy["cache_control"] = cache_control
                        result.append(block_copy)
                    else:
                        result.append(block)
                else:
                    result.append(block)
            return result
        return system

    def _add_cache_control_to_messages(
        self, messages: List[dict], structure: CacheStructure
    ) -> List[dict]:
        """Add cache_control to message blocks (except last user message)"""
        if not messages:
            return messages

        # Build cache_control with optional TTL
        cache_control = {"type": CLAUDE_CACHE_CONTROL_TYPE}
        if self.config.claude_cache_ttl and self.config.claude_cache_ttl != "5m":
            cache_control["ttl"] = self.config.claude_cache_ttl

        result = []
        cache_breakpoints_used = 0
        max_breakpoints = self.config.claude_breakpoint_count

        # Add cache control to all but the last message
        for idx, msg in enumerate(messages[:-1]):
            if cache_breakpoints_used < max_breakpoints:
                msg_copy = dict(msg)

                # Convert content to list of blocks if it's a string
                if isinstance(msg["content"], str):
                    msg_copy["content"] = [
                        {
                            "type": "text",
                            "text": msg["content"],
                            "cache_control": cache_control,
                        }
                    ]
                elif isinstance(msg["content"], list):
                    # Add cache control to text blocks
                    new_content = []
                    for block in msg["content"]:
                        if isinstance(block, dict) and block.get("type") == "text":
                            block_copy = dict(block)
                            block_copy["cache_control"] = cache_control
                            new_content.append(block_copy)
                        else:
                            new_content.append(block)
                    msg_copy["content"] = new_content

                result.append(msg_copy)
                cache_breakpoints_used += 1
            else:
                result.append(msg)

        # Add last message without cache control (it's dynamic)
        result.append(messages[-1])
        return result

    def extract_cache_metrics(self, response: Any) -> CacheMetrics:
        """Extract cache metrics from Claude response"""
        try:
            usage = getattr(response, "usage", None)

            cache_read_tokens = 0
            cache_write_tokens = 0

            if usage:
                cache_read_tokens = getattr(usage, "cache_read_input_tokens", 0)
                cache_write_tokens = getattr(usage, "cache_creation_input_tokens", 0)

            cache_hit = cache_read_tokens > 0

            metrics = CacheMetrics(
                provider="claude",
                cache_hit=cache_hit,
                cache_read_tokens=cache_read_tokens,
                cache_write_tokens=cache_write_tokens,
                input_tokens=getattr(usage, "input_tokens", 0) if usage else 0,
                output_tokens=getattr(usage, "output_tokens", 0) if usage else 0,
            )

            return metrics
        except Exception:
            logger.exception("Error extracting Claude cache metrics")
            return CacheMetrics(
                provider="claude",
                cache_hit=False,
                cache_read_tokens=0,
                input_tokens=0,
                output_tokens=0,
            )
