"""Bounded async concurrency with explicit overload behavior."""
import asyncio
from contextlib import asynccontextmanager


class Backpressure:
    def __init__(self, limit: int):
        if limit < 1:
            raise ValueError("limit must be positive")
        self._semaphore = asyncio.Semaphore(limit)

    @asynccontextmanager
    async def slot(self, wait: float = 0):
        try:
            if wait <= 0:
                if self._semaphore.locked():
                    raise RuntimeError("capacity exhausted")
                await self._semaphore.acquire()
            else:
                await asyncio.wait_for(self._semaphore.acquire(), timeout=wait)
        except TimeoutError as exc:
            raise RuntimeError("capacity exhausted") from exc
        try:
            yield
        finally:
            self._semaphore.release()
