from collections import deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request, status


class InMemoryRateLimiter:
    """Small per-process limiter for public endpoints; use a shared edge limiter across workers."""

    def __init__(self, max_entries: int = 10_000):
        self._events: dict[tuple[str, str], deque[float]] = {}
        self._lock = Lock()
        self._max_entries = max_entries

    def check(self, request: Request, bucket: str, limit: int, window_seconds: int) -> None:
        client_ip = request.client.host if request.client else "unknown"
        key = (bucket, client_ip)
        now = monotonic()
        cutoff = now - window_seconds
        with self._lock:
            events = self._events.get(key)
            if events is None:
                if len(self._events) >= self._max_entries:
                    self._events = {
                        entry_key: entry_events
                        for entry_key, entry_events in self._events.items()
                        if entry_events and entry_events[-1] > cutoff
                    }
                events = self._events.setdefault(key, deque())
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= limit:
                retry_after = max(1, int(events[0] + window_seconds - now))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Terlalu banyak permintaan. Coba lagi setelah beberapa saat.",
                    headers={"Retry-After": str(retry_after)},
                )
            events.append(now)

    def clear(self) -> None:
        with self._lock:
            self._events.clear()


rate_limiter = InMemoryRateLimiter()
