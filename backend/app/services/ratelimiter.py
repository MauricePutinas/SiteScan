"""In-Memory Rate-Limiting + globaler Tages-Cap.

Single-Process tauglich (v1). Bei Multi-Worker -> Redis-Backend (Scale-Pfad).
Kostenkontrolle: jeder Audit verbraucht PSI-Quota + CPU.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from ..config import settings


class RateLimiter:
    def __init__(self, per_hour: int, daily_cap: int) -> None:
        self.per_hour = per_hour
        self.daily_cap = daily_cap
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._day_count = 0
        self._day_start = time.time()
        self._lock = threading.Lock()

    def _roll_day(self, now: float) -> None:
        if now - self._day_start >= 86_400:
            self._day_start = now
            self._day_count = 0

    def check(self, ip: str) -> tuple[bool, str | None]:
        """True = erlaubt. Sonst (False, Grund)."""
        now = time.time()
        with self._lock:
            self._roll_day(now)
            if self._day_count >= self.daily_cap:
                return False, "Tageslimit erreicht. Bitte morgen erneut versuchen."

            window = self._hits[ip]
            cutoff = now - 3600
            while window and window[0] < cutoff:
                window.popleft()
            if len(window) >= self.per_hour:
                return False, f"Zu viele Audits ({self.per_hour}/Stunde). Kurz warten."

            window.append(now)
            self._day_count += 1
            return True, None

    def refund(self, ip: str) -> None:
        """Gibt ein Kontingent zurueck (z. B. bei Cache-Treffer / Validierungsfehler)."""
        with self._lock:
            if self._hits[ip]:
                self._hits[ip].pop()
            if self._day_count > 0:
                self._day_count -= 1


rate_limiter = RateLimiter(settings.rate_limit_per_hour, settings.global_daily_cap)
