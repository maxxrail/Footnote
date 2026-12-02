"""API keys and per-key rate limits.

Keys come from `API_KEYS` (comma-separated) and are compared in constant time. Only a
short sha256 prefix of a key (`key_id`) is ever logged or stored. With no keys configured
auth is off (local use); the app logs a warning at startup.

Rate limits are sliding windows held in memory, per key (or per client IP when auth is
off). They are per process: one instance is what the deploy runs (ADR 0008).
"""

from __future__ import annotations

import hashlib
import hmac
import threading
import time
from collections import deque
from collections.abc import Callable


def key_id(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]


def match_key(presented: str | None, keys: list[str]) -> str | None:
    """The key_id of `presented` if it is one of `keys` (constant-time compare), else None."""
    if not presented:
        return None
    found = None
    for k in keys:
        if hmac.compare_digest(presented.encode("utf-8"), k.encode("utf-8")):
            found = k
    return key_id(found) if found is not None else None


class RateLimiter:
    """At most `limit` events per `window` seconds per caller."""

    def __init__(
        self, limit: int, window: float, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.limit = limit
        self.window = window
        self.clock = clock
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, caller: str) -> float | None:
        """Record one event. Returns None if allowed, else seconds until the next slot."""
        now = self.clock()
        with self._lock:
            q = self._events.setdefault(caller, deque())
            while q and q[0] <= now - self.window:
                q.popleft()
            if len(q) >= self.limit:
                return max(0.0, q[0] + self.window - now)
            q.append(now)
            return None
