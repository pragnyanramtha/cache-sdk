"""Integration-style tests covering strategy reuse and stream paths."""

from __future__ import annotations

from time import perf_counter
from typing import Any, Dict

import pytest

from cache_sdk.clients.base import BaseAsyncCacheClient, BaseCacheClient
from cache_sdk.clients.proxies import MessageProxy
from cache_sdk.core.config import CacheConfig
from cache_sdk.utils.helpers import estimate_tokens


class DummyClient(BaseCacheClient):
    """Lightweight client to exercise sync proxy helpers without network calls."""

    def __init__(self, cache_config: CacheConfig | None = None):
        super().__init__(cache_config=cache_config or CacheConfig(min_cache_tokens=0))

    def _get_provider_name(self) -> str:
        return "openai"

    def send(self, **kwargs: Dict[str, Any]) -> Dict[str, Any]:
        return self._execute_cached(lambda **request: {"request": request}, kwargs)


class AsyncDummyClient(BaseAsyncCacheClient):
    """Lightweight client to exercise async proxy helpers without network calls."""

    def __init__(self, cache_config: CacheConfig | None = None):
        super().__init__(cache_config=cache_config or CacheConfig(min_cache_tokens=0))

    def _get_provider_name(self) -> str:
        return "claude"

    async def send(self, **kwargs: Dict[str, Any]) -> Dict[str, Any]:
        async def _create(**request: Dict[str, Any]) -> Dict[str, Any]:
            return {"request": request}

        return await self._execute_cached_async(_create, kwargs)


class FakeStream:
    """Minimal stream stub that returns a final message for metrics extraction."""

    def __enter__(self) -> "FakeStream":
        return self

    def __exit__(self, *args: Any) -> bool:
        return False

    def __iter__(self):
        return iter([])

    def get_final_message(self) -> Dict[str, Any]:
        return {"usage": None}


class FakeMessages:
    def __init__(self, stream: FakeStream):
        self.stream_obj = stream
        self.stream_called = False

    def create(self, **kwargs: Any) -> Dict[str, Any]:
        return {"ok": True, "request": kwargs}

    def stream(self, **kwargs: Any) -> FakeStream:
        self.stream_called = True
        return self.stream_obj


def test_strategy_reuse_across_sync_calls():
    client = DummyClient()
    client.send(system="s1", model="gpt-4", messages=[{"role": "user", "content": "Hi"}])
    first_strategy = client._current_strategy

    client.send(system="s2", model="gpt-4", messages=[{"role": "user", "content": "Hi again"}])

    assert client._current_strategy is first_strategy
    assert len(client.metrics_collector.get_metrics()) == 2


@pytest.mark.asyncio
async def test_strategy_reuse_across_async_calls():
    client = AsyncDummyClient()
    await client.send(system="s1", messages=[{"role": "user", "content": "Hello"}])
    first_strategy = client._current_strategy

    await client.send(system="s2", messages=[{"role": "user", "content": "Hello again"}])

    assert client._current_strategy is first_strategy
    assert client.metrics_collector.stats.total_requests == 2


def test_stream_proxy_records_metrics():
    client = DummyClient()
    proxy = MessageProxy(client, FakeMessages(FakeStream()))

    with proxy.stream(system="prompt"):
        pass

    assert client.metrics_collector.stats.total_requests == 1


def test_estimate_tokens_performance():
    sample = "Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 200
    start = perf_counter()
    for _ in range(1000):
        estimate_tokens(sample)
    duration = perf_counter() - start

    # Lightweight benchmark to detect regressions in estimator cost
    assert duration < 0.75
