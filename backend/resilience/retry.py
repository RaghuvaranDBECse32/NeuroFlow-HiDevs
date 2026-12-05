"""Bounded exponential retry helper."""
import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def retry(operation: Callable[[], Awaitable[T]], attempts: int = 3,
                base_delay: float = 0.1, timeout: float = 10.0) -> T:
    if attempts < 1 or base_delay < 0 or timeout <= 0:
        raise ValueError("invalid retry policy")
    for attempt in range(attempts):
        try:
            return await asyncio.wait_for(operation(), timeout=timeout)
        except Exception:
            if attempt + 1 == attempts:
                raise
            await asyncio.sleep(base_delay * (2 ** attempt))
    raise RuntimeError("unreachable")
