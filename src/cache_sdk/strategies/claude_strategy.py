"""Claude-specific caching strategy"""

from cache_sdk.strategies.base import CacheStrategy
from cache_sdk.core.structures import CacheStructure, CacheMetrics, CacheRegionType
from cache_sdk.core.config import CacheConfig


class ClaudeCacheStrategy(CacheStrategy):
    """Implements caching for Anthropic's Claude API using cache_control"""

    def __init__(self, config: CacheConfig):
        super().__init__(config)

    def optimize_request(self, request: dict, structure: CacheStructure) -> dict:
        """
        Add cache_control directives to Claude request

        Claude supports up to 4 cache breakpoints via cache_control blocks
        """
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

    def _add_cache_control_to_system(self, system, structure: CacheStructure):
        """Add cache_control to system prompt"""
        if isinstance(system, str):
            # Simple string system prompt
            return [
                {
                    "type": "text",
                    "text": system,
                    "cache_control": {"type": "ephemeral"},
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
                        block_copy["cache_control"] = {"type": "ephemeral"}
                        result.append(block_copy)
                    else:
                        result.append(block)
                else:
                    result.append(block)
            return result
        return system

    def _add_cache_control_to_messages(self, messages: list, structure: CacheStructure) -> list:
        """Add cache_control to message blocks (except last user message)"""
        if not messages:
            return messages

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
                            "cache_control": {"type": "ephemeral"},
                        }
                    ]
                elif isinstance(msg["content"], list):
                    # Add cache control to text blocks
                    new_content = []
                    for block in msg["content"]:
                        if isinstance(block, dict) and block.get("type") == "text":
                            block_copy = dict(block)
                            block_copy["cache_control"] = {"type": "ephemeral"}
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

    def extract_cache_metrics(self, response) -> CacheMetrics:
        """Extract cache metrics from Claude response"""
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
