"""Wall-detour A* keeps one hop so ticks do not oscillate."""
from __future__ import annotations

from types import SimpleNamespace

from app._03_world import ActionType
from app._04_decision.behaviors.unstick import (
    SCRATCH_WALL_DETOUR_HOP,
    SCRATCH_WALL_DETOUR_TID,
    try_combat_wall_detour,
)


class _Board:
    def __init__(self, origin):
        self.world_origin = origin
        self.current_target_id = 7
        self.current_goal = None
        self.scratch = {}
        self.intents = []

    def emit(self, action, **kwargs):
        self.intents.append(SimpleNamespace(action=action, **kwargs))


def test_wall_detour_keeps_the_same_hop(monkeypatch) -> None:
    origin = SimpleNamespace(x=10, y=10)
    board = _Board(origin)
    board.scratch[SCRATCH_WALL_DETOUR_TID] = 7
    board.scratch[SCRATCH_WALL_DETOUR_HOP] = [14, 10]
    stand = (20, 10)
    obj = SimpleNamespace(track_id=7)
    state = SimpleNamespace(get_object=lambda _tid: obj)

    monkeypatch.setattr("app._04_decision.dungeon.is_dungeon_map", lambda: False)
    monkeypatch.setattr(
        "app._04_decision.combat_query.can_engage_target",
        lambda *_a, **_k: False,
    )
    monkeypatch.setattr(
        "app._04_decision.combat_query.attack_line_clear",
        lambda *_a, **_k: False,
    )
    monkeypatch.setattr(
        "app._04_decision.combat_query.object_absolute_tile",
        lambda *_a, **_k: stand,
    )
    monkeypatch.setattr(
        "app._04_decision.behaviors.unstick.get_terrain_map",
        lambda: SimpleNamespace(is_walkable=lambda *_a, **_k: True),
    )
    monkeypatch.setattr(
        "app._04_decision.pathfinding.plan_travel_click",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("must keep hop")),
    )

    assert try_combat_wall_detour(state, board) is True
    assert board.scratch[SCRATCH_WALL_DETOUR_HOP] == [14, 10]
    assert board.intents and board.intents[-1].action is ActionType.SEARCHING
    assert board.intents[-1].reason == "wall detour A*"
