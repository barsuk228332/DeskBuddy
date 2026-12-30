"""Pet state transitions."""
from enum import StrEnum


class PetState(StrEnum):
    IDLE = "idle"
    WALK = "walk"
    RUN = "run"
    SIT = "sit"
    SLEEP = "sleep"
    HAPPY = "happy"
    SURPRISED = "surprised"
    CODING = "coding"


class StateMachine:
    def __init__(self) -> None:
        self.state = PetState.IDLE

    def transition(self, requested: str, available: set[str]) -> str:
        self.state = PetState(requested) if requested in available else PetState.IDLE
        return self.state.value
