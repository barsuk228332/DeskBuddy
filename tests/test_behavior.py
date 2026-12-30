import random

from deskbuddy.core.behavior import BehaviorEngine, BehaviorScheduler
from deskbuddy.core.state_machine import PetState, StateMachine


def test_behavior_actions_are_weighted_and_valid():
    engine = BehaviorEngine(random.Random(4))
    actions = [engine.next_action(allow_sleep=False) for _ in range(100)]
    assert all(action.state in set(PetState) for action in actions)
    assert all(action.state != PetState.SLEEP for action in actions)
    assert any(action.movement == "walk" for action in actions)
    assert any(action.movement == "run" for action in actions)
    assert all(action.duration > 0 for action in actions)


def test_scheduler_emits_selected_action():
    emitted = []
    action = BehaviorScheduler(BehaviorEngine(random.Random(2)), emitted.append).tick()
    assert emitted == [action]


def test_state_machine_falls_back_to_idle_for_custom_pet():
    machine = StateMachine()
    assert machine.transition("curious", {"idle", "walk"}) == "idle"
    assert machine.transition("walk", {"idle", "walk"}) == "walk"
