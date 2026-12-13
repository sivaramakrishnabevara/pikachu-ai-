"""
PIKACHU AI — Bounded Exponential Backoff & Error Classification (Section 33)
"""
from __future__ import annotations

import asyncio
from typing import Awaitable, Callable, TypeVar

T = TypeVar("T")

PERMANENT_ERROR_MARKERS = [
    "permission", "unauthorized", "forbidden", "invalid_grant",
    "policy", "safety", "copyright", "not approved", "rejected",
]


def is_permanent_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(m in msg for m in PERMANENT_ERROR_MARKERS)


async def retry_with_backoff(
    fn: Callable[[], Awaitable[T]],
    max_attempts: int = 3,
    base_delay_sec: float = 2.0,
) -> T:
    last_exc: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return await fn()
        except Exception as exc:
            last_exc = exc
            if is_permanent_error(exc) or attempt >= max_attempts:
                raise
            await asyncio.sleep(base_delay_sec * (2 ** (attempt - 1)))
    assert last_exc is not None
    raise last_exc
