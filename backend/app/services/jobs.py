"""In-Process Job-Bus + Concurrency-Limit.

v1 laeuft im selben Prozess (kein Redis noetig): ein asyncio-Pub/Sub fuer SSE
und eine Semaphore als Concurrency-Begrenzer. Status liegt IMMER zusaetzlich in
der DB -> Polling-Fallback verliert nie einen Job. Scale-Pfad: arq/Redis.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict

from ..config import settings


class JobBus:
    def __init__(self) -> None:
        self._subs: dict[str, set[asyncio.Queue]] = defaultdict(set)

    def subscribe(self, audit_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=64)
        self._subs[audit_id].add(q)
        return q

    def unsubscribe(self, audit_id: str, q: asyncio.Queue) -> None:
        self._subs.get(audit_id, set()).discard(q)
        if not self._subs.get(audit_id):
            self._subs.pop(audit_id, None)

    def publish(self, audit_id: str, event: dict) -> None:
        for q in list(self._subs.get(audit_id, ())):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass


bus = JobBus()

_semaphore: asyncio.Semaphore | None = None


def get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(settings.max_concurrency)
    return _semaphore
