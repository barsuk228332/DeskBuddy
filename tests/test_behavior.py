import random

from deskbuddy.core.behavior import BehaviorEngine, BehaviorScheduler, Personality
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


def test_state_machine_accepts_all_personality_actions():
    machine = StateMachine()
    available = {state.value for state in PetState}
    for state in ("idle", "walk", "run", "sit", "sleep", "rest", "explore"):
        assert machine.transition(state, available) == state


def test_utility_prioritizes_sleep_when_exhausted():
    engine = BehaviorEngine(random.Random(1), Personality(energy=7, fatigue=96))
    scores = engine.scores(allow_sleep=True)
    assert scores["sleep"] >= 85
    assert engine.scores(allow_sleep=False)["sleep"] == 0


def test_sleep_restores_energy_and_reduces_fatigue():
    needs = Personality(energy=30, fatigue=70)
    engine = BehaviorEngine(random.Random(1), needs)
    engine.apply_action("sleep")
    assert needs.energy > 30
    assert needs.fatigue < 70
    assert all(0 <= value <= 100 for value in (needs.energy, needs.mood, needs.curiosity, needs.boredom, needs.fatigue))


def test_action_cooldown_reduces_utility():
    engine = BehaviorEngine(random.Random(3))
    now = 100.0
    engine._last_action["run"] = now
    scores = engine.scores(now=now + 1)
    assert scores["run"] < engine.scores(now=now + 30)["run"]
