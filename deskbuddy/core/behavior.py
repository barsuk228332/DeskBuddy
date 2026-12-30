"""Lightweight Utility AI and randomized action scheduling."""
from __future__ import annotations

from dataclasses import dataclass
import random
import time
from typing import Callable

from .state_machine import PetState


@dataclass
class Personality:
    energy: float = 72.0
    mood: float = 66.0
    curiosity: float = 48.0
    boredom: float = 24.0
    fatigue: float = 18.0

    def clamp(self) -> None:
        for field in ("energy", "mood", "curiosity", "boredom", "fatigue"):
            setattr(self, field, max(0.0, min(100.0, getattr(self, field))))


@dataclass(frozen=True)
class Action:
    state: PetState
    duration: float
    movement: str = "none"
    utility: float = 0.0


class BehaviorEngine:
    """Score available actions from needs, then sample among useful choices."""

    COOLDOWNS = {
        "run": 18.0, "sleep": 32.0, "explore": 12.0,
        "walk": 5.0, "sit": 3.0, "rest": 5.0,
    }

    def __init__(self, rng: random.Random | None = None, personality: Personality | None = None) -> None:
        self.rng = rng or random.Random()
        self.personality = personality or Personality()
        self._last_action: dict[str, float] = {}
        self._last_update = time.monotonic()

    def scores(self, allow_sleep: bool = True, now: float | None = None) -> dict[str, float]:
        p = self.personality
        now = time.monotonic() if now is None else now
        raw = {
            "idle": 8 + p.boredom * 0.035 + p.fatigue * 0.025,
            "walk": 8 + p.boredom * 0.28 + p.curiosity * 0.15 + p.energy * 0.08 - p.fatigue * 0.18,
            "run": 2 + p.energy * 0.23 + p.mood * 0.10 - p.fatigue * 0.42,
            "sit": 5 + p.fatigue * 0.23 + (100 - p.energy) * 0.14,
            "rest": 4 + (100 - p.energy) * 0.35 + p.fatigue * 0.28,
            "sleep": 2 + p.fatigue * 0.54 + (100 - p.energy) * 0.34 if allow_sleep else 0,
            "explore": 2 + p.curiosity * 0.40 + p.boredom * 0.22 - p.fatigue * 0.16,
        }
        result = {}
        for action, score in raw.items():
            remaining = self.COOLDOWNS.get(action, 0) - (now - self._last_action.get(action, float("-inf")))
            cooldown_factor = 0.12 if remaining > 0 else 1.0
            result[action] = max(0.1, score) * cooldown_factor if score > 0 else 0.0
        # Strong needs take priority over a recently used action.
        if allow_sleep and (p.fatigue > 88 or (p.energy < 12 and p.fatigue > 58)):
            result["sleep"] = max(result["sleep"], 85.0)
        return result

    def next_action(self, allow_sleep: bool = True, frequency: float = 1.0) -> Action:
        weights = self.scores(allow_sleep)
        keys = list(weights)
        action_name = self.rng.choices(keys, weights=[weights[key] for key in keys], k=1)[0]
        state = PetState(action_name)
        if action_name in {"walk", "explore"}:
            duration = self.rng.uniform(3.0, 9.0)
            movement = "walk"
        elif action_name == "run":
            duration, movement = self.rng.uniform(1.2, 3.2), "run"
        elif action_name == "sleep":
            duration, movement = self.rng.uniform(16.0, 34.0), "none"
        else:
            duration, movement = self.rng.uniform(2.5, 8.0), "none"
        frequency = max(0.3, min(2.5, float(frequency)))
        self._last_action[action_name] = time.monotonic()
        self.apply_action(action_name)
        return Action(state, duration / frequency, movement, weights[action_name])

    def apply_action(self, action: str) -> None:
        """Update needs after an action, then apply slow passive changes."""
        now = time.monotonic()
        elapsed = max(0.0, min(60.0, now - self._last_update))
        p = self.personality
        p.energy -= elapsed * 0.10
        p.fatigue += elapsed * 0.11
        p.boredom += elapsed * 0.09
        p.curiosity -= elapsed * 0.025
        p.mood -= elapsed * 0.015
        self._last_update = now
        effects = {
            "walk": (-8, 5, 8, -18, 8),
            "explore": (-8, 8, -18, -22, 6),
            "run": (-20, 10, 8, -24, 14),
            "sit": (5, -8, 5, 7, 0),
            "rest": (11, -16, 2, 5, 0),
            "sleep": (27, -34, -4, 8, 4),
            "idle": (0, 0, 1, 2, 0),
        }
        energy, fatigue, curiosity, boredom, mood = effects.get(action, (0, 0, 0, 0, 0))
        p.energy += energy
        p.fatigue += fatigue
        p.curiosity += curiosity
        p.boredom += boredom
        p.mood += mood
        p.clamp()

    def next_delay(self, frequency: float = 1.0) -> float:
        frequency = max(0.3, min(2.5, float(frequency)))
        return self.rng.uniform(2.0, 6.0) / frequency


class BehaviorScheduler:
    """Timer adapter that emits one Utility AI decision per tick."""

    def __init__(self, engine: BehaviorEngine, emit: Callable[[Action], None]) -> None:
        self.engine, self.emit = engine, emit

    def tick(self, allow_sleep: bool = True, frequency: float = 1.0) -> Action:
        action = self.engine.next_action(allow_sleep, frequency)
        self.emit(action)
        return action
