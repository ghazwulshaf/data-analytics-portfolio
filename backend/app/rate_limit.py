from collections import deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request, status


class InMemoryRateLimiter:
    """Small per-process limiter for public endpoints; use a shared edge limiter across workers."""

    def __init__(self, max_entries: int = 10_000):
        self._events: dict[tuple[str, str], deque[float]] = {}
        self._windows: dict[tuple[str, str], int] = {}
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
                    for entry_key, entry_events in list(self._events.items()):
                        entry_cutoff = now - self._windows[entry_key]
                        while entry_events and entry_events[0] <= entry_cutoff:
                            entry_events.popleft()
                        if not entry_events:
                            self._events.pop(entry_key, None)
                            self._windows.pop(entry_key, None)
                    if len(self._events) >= self._max_entries:
                        raise HTTPException(
                            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                            detail="Batas kapasitas pembatas permintaan tercapai. Coba lagi nanti.",
                        )
                events = deque()
                self._events[key] = events
            self._windows[key] = window_seconds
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
            self._windows.clear()


rate_limiter = InMemoryRateLimiter()
