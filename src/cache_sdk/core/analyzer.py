"""Cache analysis - Identifies static/dynamic content in requests"""

from cache_sdk.core.structures import (
    CacheRegion,
    CacheRegionType,
    CacheStructure,
    ContentType,
)


class CacheAnalyzer:
    """Analyzes request structure to identify cacheable regions"""

    def __init__(self, min_cache_tokens: int = 1024):
        self.min_cache_tokens = min_cache_tokens

    def analyze(self, request: dict, provider: str = "unknown") -> CacheStructure:
        """
        Analyze a request to identify cacheable regions

        Args:
            request: The request dict (messages, system, tools, etc.)
            provider: The AI provider name

        Returns:
            CacheStructure with identified regions
        """
        structure = CacheStructure(provider=provider)
        regions: list[CacheRegion] = []
        token_count = 0

        # Analyze system prompt (usually static)
        if "system" in request:
            system = request["system"]
            if isinstance(system, str):
                system_tokens = self._estimate_tokens(system)
                token_count += system_tokens
                regions.append(
                    CacheRegion(
                        type=CacheRegionType.STATIC,
                        content_type=ContentType.SYSTEM,
                        start_token=0,
                        end_token=system_tokens,
                        content=system[:100],  # Store summary
                        priority=2,  # High priority
                    )
                )
            elif isinstance(system, list):
                offset = 0
                for idx, item in enumerate(system):
                    if isinstance(item, dict) and "text" in item:
                        text = item["text"]
                        tokens = self._estimate_tokens(text)
                        regions.append(
                            CacheRegion(
                                type=CacheRegionType.STATIC,
                                content_type=ContentType.SYSTEM,
                                start_token=offset,
                                end_token=offset + tokens,
                                content=text[:100],
                                priority=2,
                            )
                        )
                        offset += tokens
                        token_count += tokens

        # Analyze tools (usually stable)
        if "tools" in request:
            tools = request["tools"]
            if isinstance(tools, list):
                tools_str = str(tools)
                tools_tokens = self._estimate_tokens(tools_str)
                offset = token_count
                token_count += tools_tokens
                regions.append(
                    CacheRegion(
                        type=CacheRegionType.STABLE,
                        content_type=ContentType.TOOL,
                        start_token=offset,
                        end_token=offset + tools_tokens,
                        content=tools_str[:100],
                        priority=1,
                    )
                )

        # Analyze messages (mixed static/dynamic)
        if "messages" in request:
            messages = request["messages"]
            if isinstance(messages, list):
                offset = token_count
                # First messages are usually more stable (context/examples)
                for idx, msg in enumerate(messages[:-1]):  # All but last
                    msg_str = str(msg)
                    msg_tokens = self._estimate_tokens(msg_str)
                    # Earlier messages are more likely to be examples/static
                    region_type = (
                        CacheRegionType.STABLE if idx < 2 else CacheRegionType.STATIC
                    )
                    regions.append(
                        CacheRegion(
                            type=region_type,
                            content_type=ContentType.MESSAGE,
                            start_token=offset,
                            end_token=offset + msg_tokens,
                            content=msg_str[:50],
                            priority=0,
                        )
                    )
                    offset += msg_tokens

                # Last message is dynamic (user query)
                if messages:
                    last_msg = messages[-1]
                    last_msg_str = str(last_msg)
                    last_msg_tokens = self._estimate_tokens(last_msg_str)
                    regions.append(
                        CacheRegion(
                            type=CacheRegionType.DYNAMIC,
                            content_type=ContentType.USER,
                            start_token=offset,
                            end_token=offset + last_msg_tokens,
                            content=last_msg_str[:50],
                            priority=0,
                        )
                    )
                    offset += last_msg_tokens

        structure.regions = regions

        # Calculate total tokens from all regions
        if regions:
            structure.total_tokens = max(r.end_token for r in regions)
        else:
            structure.total_tokens = 0

        # Calculate cacheable tokens (everything except dynamic)
        structure.cacheable_tokens = sum(
            r.token_count
            for r in regions
            if r.type in (CacheRegionType.STATIC, CacheRegionType.STABLE)
        )

        return structure

    def _estimate_tokens(self, text: str) -> int:
        """
        Rough estimate of token count
        Rule of thumb: 1 token ≈ 4 characters
        """
        if isinstance(text, str):
            return max(1, len(text) // 4)
        return 1

    def should_cache(self, structure: CacheStructure) -> bool:
        """Determine if request should use caching"""
        return structure.cacheable_tokens >= self.min_cache_tokens
