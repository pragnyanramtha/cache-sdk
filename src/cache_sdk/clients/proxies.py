"""Shared proxy helpers to reduce sync/async duplication across clients."""

from __future__ import annotations

from typing import Any

from cache_sdk.clients.base import CacheClientMixin


class CompletionsProxy:
    """Intercepts synchronous completion calls to apply caching."""

    def __init__(self, client: CacheClientMixin, completions: Any):
        self.client = client
        self._completions = completions

    def create(self, **kwargs: Any) -> Any:
        return self.client._execute_cached(self._completions.create, kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._completions, name)


class AsyncCompletionsProxy:
    """Intercepts asynchronous completion calls to apply caching."""

    def __init__(self, client: CacheClientMixin, completions: Any):
        self.client = client
        self._completions = completions

    async def create(self, **kwargs: Any) -> Any:
        return await self.client._execute_cached_async(self._completions.create, kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._completions, name)


class ChatProxy:
    """Proxy for chat attribute to intercept completions.create"""

    def __init__(self, client: CacheClientMixin, chat: Any):
        self.client = client
        self._chat = chat

    def __getattr__(self, name: str) -> Any:
        if name == "completions":
            return CompletionsProxy(self.client, self._chat.completions)
        return getattr(self._chat, name)


class AsyncChatProxy:
    """Proxy for async chat attribute to intercept completions.create"""

    def __init__(self, client: CacheClientMixin, chat: Any):
        self.client = client
        self._chat = chat

    def __getattr__(self, name: str) -> Any:
        if name == "completions":
            return AsyncCompletionsProxy(self.client, self._chat.completions)
        return getattr(self._chat, name)


class MessageProxy:
    """Proxy for messages to intercept create/stream calls (sync)."""

    def __init__(self, client: CacheClientMixin, messages: Any):
        self.client = client
        self._messages = messages

    def create(self, **kwargs: Any) -> Any:
        return self.client._execute_cached(self._messages.create, kwargs)

    def stream(self, **kwargs: Any) -> Any:
        optimized_request = self.client._optimize_request(dict(kwargs))
        stream = self._messages.stream(**optimized_request)
        return StreamProxy(stream, self.client)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._messages, name)


class AsyncMessageProxy:
    """Proxy for messages to intercept create/stream calls (async)."""

    def __init__(self, client: CacheClientMixin, messages: Any):
        self.client = client
        self._messages = messages

    async def create(self, **kwargs: Any) -> Any:
        return await self.client._execute_cached_async(self._messages.create, kwargs)

    def stream(self, **kwargs: Any) -> Any:
        optimized_request = self.client._optimize_request(dict(kwargs))
        stream = self._messages.stream(**optimized_request)
        return StreamProxy(stream, self.client)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._messages, name)


class StreamProxy:
    """Wrap streaming responses to record metrics once complete."""

    def __init__(self, stream: Any, client: CacheClientMixin):
        self.stream = stream
        self.client = client

    def __enter__(self) -> Any:
        return self.stream.__enter__()

    def __exit__(self, *args: Any) -> Any:
        result = self.stream.__exit__(*args)
        self._capture_metrics()
        return result

    def __iter__(self):
        return iter(self.stream)

    def __aiter__(self):
        if hasattr(self.stream, "__aiter__"):
            return self.stream.__aiter__()
        return iter(self.stream)

    def _capture_metrics(self) -> None:
        if hasattr(self.stream, "get_final_message"):
            response = self.stream.get_final_message()
            self.client._record_metrics(response)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.stream, name)
