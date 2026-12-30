"""Small priority-aware reaction queue with per-event cooldowns."""
from __future__ import annotations

from dataclasses import dataclass, field
import heapq
import time
from typing import Callable


@dataclass(order=True)
class Reaction:
    priority: int
    queued_at: float = field(compare=True)
    event: str = field(compare=False)
    animation: str = field(compare=False)


class EventBus:
    def __init__(self, cooldown: float = 1.5) -> None:
        self.cooldown = cooldown
        self._last: dict[str, float] = {}
        self._queue: list[Reaction] = []
        self._listeners: list[Callable[[str, str], None]] = []

    def subscribe(self, callback: Callable[[str, str], None]) -> None:
        self._listeners.append(callback)

    def publish(self, event: str, animation: str, priority: int = 10) -> bool:
        now = time.monotonic()
        if now - self._last.get(event, float("-inf")) < self.cooldown:
            return False
        self._last[event] = now
        heapq.heappush(self._queue, Reaction(-priority, now, event, animation))
        return True

    def dispatch_next(self) -> bool:
        if not self._queue:
            return False
        item = heapq.heappop(self._queue)
        for callback in tuple(self._listeners):
            callback(item.event, item.animation)
        return True
