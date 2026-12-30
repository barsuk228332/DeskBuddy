"""Pet state transitions."""
from enum import Enum


class PetState(str, Enum):
    IDLE = "idle"
    WALK = "walk"
    RUN = "run"
    SIT = "sit"
    SLEEP = "sleep"
    HAPPY = "happy"
    SURPRISED = "surprised"
    CURIOUS = "curious"
    DRAGGED = "dragged"
    CODING = "coding"
    REST = "rest"
    EXPLORE = "explore"


class StateMachine:
    def __init__(self) -> None:
        self.state = PetState.IDLE

    def transition(self, requested: str, available: set[str]) -> str:
        self.state = PetState(requested) if requested in available else PetState.IDLE
        return self.state.value
