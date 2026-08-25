import asyncio
import time
import logging

logger = logging.getLogger("sync.leaky_bucket")

class AsyncLeakyBucket:
    """
    Enforces a smooth, deterministic request rate across async tasks.
    Default interval: 0.35s (350ms) -> ~2.85 req/sec (Safe for Notion's 3 req/sec limit).
    """
    def __init__(self, interval_seconds: float = 0.35):
        self.interval = interval_seconds
        self.last_leak_time = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self):
        """Waits until enough time has elapsed since the last request."""
        async with self._lock:
            now = time.time()
            elapsed = now - self.last_leak_time
            if elapsed < self.interval:
                delay = self.interval - elapsed
                logger.debug(f"Pacing request: sleeping {delay:.3f}s to respect rate limit")
                await asyncio.sleep(delay)
            self.last_leak_time = time.time()

# Global default limiter for Notion operations
notion_rate_limiter = AsyncLeakyBucket(interval_seconds=0.35)
