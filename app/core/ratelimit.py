from __future__ import annotations

import ipaddress
import math
import threading
import time
from collections import deque

from fastapi import HTTPException, Request, status


def client_ip(request: Request) -> str:
    """Cloudflare's CF-Connecting-IP first, else the address uvicorn's proxy handling trusted.

    X-Forwarded-For is never read here. Its first hop is whatever the client sent.
    """
    try:
        return str(ipaddress.ip_address(request.headers.get("cf-connecting-ip", "").strip()))
    except ValueError:
        return request.client.host if request.client else "unknown"


class LoginLimiter:
    """Sliding window per client IP. Every attempt counts, so parallel guesses cannot race past it."""

    MAX_KEYS = 10_000

    def __init__(self, attempts: int = 5, window_seconds: float = 600.0) -> None:
        self.attempts = attempts
        self.window = window_seconds
        self.clock = time.monotonic
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def retry_after(self, key: str) -> int | None:
        now = self.clock()
        with self._lock:
            if len(self._hits) > self.MAX_KEYS:
                self._hits = {k: v for k, v in self._hits.items() if v and v[-1] > now - self.window}
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= now - self.window:
                hits.popleft()
            if len(hits) >= self.attempts:
                return max(1, math.ceil(hits[0] + self.window - now))
            hits.append(now)
            return None

    def check(self, request: Request) -> None:
        wait = self.retry_after(client_ip(request))
        if wait is not None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="For mange innloggingsforsøk. Prøv igjen senere.",
                headers={"Retry-After": str(wait)},
            )
