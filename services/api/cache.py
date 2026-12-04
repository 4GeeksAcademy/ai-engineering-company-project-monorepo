"""Small in-process TTL cache for repeatable, non-personal API reads."""

from __future__ import annotations

from copy import deepcopy
import time
from threading import RLock
from typing import Any

_store: dict[str, tuple[float, Any]] = {}
_lock = RLock()


def cache_get(key: str) -> Any | None:
    now = time.monotonic()
    with _lock:
        entry = _store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if now >= expires_at:
            del _store[key]
            return None
        return deepcopy(value)


def cache_set(key: str, value: Any, ttl_seconds: int) -> None:
    if ttl_seconds <= 0:
        return
    with _lock:
        _store[key] = (time.monotonic() + ttl_seconds, deepcopy(value))


def cache_invalidate_prefix(prefix: str) -> None:
    with _lock:
        for key in [key for key in _store if key.startswith(prefix)]:
            del _store[key]


def cache_clear() -> None:
    with _lock:
        _store.clear()
