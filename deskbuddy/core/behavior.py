"""Weighted autonomous behavior decisions, separated from character artwork."""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Callable

from .state_machine import PetState


@dataclass(frozen=True)
class Action:
    state: PetState
    duration: float
    movement: str = "none"


class BehaviorEngine:
    """Choose natural actions and randomized next-action delays."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()

    def next_action(self, allow_sleep: bool = True, frequency: float = 1.0) -> Action:
        choices = [
            (PetState.IDLE, 24), (PetState.WALK, 28), (PetState.RUN, 5),
            (PetState.SIT, 18), (PetState.CURIOUS, 8),
        ]
        if allow_sleep:
            choices.append((PetState.SLEEP, 9))
        state = self.rng.choices([item[0] for item in choices], [item[1] for item in choices], k=1)[0]
        if state in (PetState.WALK, PetState.RUN):
            duration = self.rng.uniform(3.0, 9.0) if state == PetState.WALK else self.rng.uniform(1.2, 3.2)
            movement = "walk" if state == PetState.WALK else "run"
        elif state == PetState.SLEEP:
            duration, movement = self.rng.uniform(16.0, 34.0), "none"
        else:
            duration, movement = self.rng.uniform(2.5, 8.0), "none"
        frequency = max(0.1, min(5.0, float(frequency)))
        return Action(state, duration, movement)

    def next_delay(self, frequency: float = 1.0) -> float:
        frequency = max(0.1, min(5.0, float(frequency)))
        return self.rng.uniform(2.0, 6.0) / frequency


class BehaviorScheduler:
    """Testable timer adapter; callers decide how to render/move an action."""

    def __init__(self, engine: BehaviorEngine, emit: Callable[[Action], None]) -> None:
        self.engine, self.emit = engine, emit

    def tick(self, allow_sleep: bool = True, frequency: float = 1.0) -> Action:
        action = self.engine.next_action(allow_sleep, frequency)
        self.emit(action)
        return action
