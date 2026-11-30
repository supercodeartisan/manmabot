"""Party clicks skip a player's sprite. Solo clicks keep the center only."""
from __future__ import annotations

import sys
import types

# Follow tests import body_pose through ``app._05_action``, which pulls cv2.
if "cv2" not in sys.modules:
    sys.modules["cv2"] = types.ModuleType("cv2")

from app._02_state.objects import ObjectStatus, ObjectType, Relationship
from app._03_world.space.world_coords import WorldOrigin
from app._04_decision.avoidance import click_bodies


class _Body:
    def __init__(self, kind: ObjectType, x: int, y: int, track: int) -> None:
        self.object_type = kind
        self.status = ObjectStatus.ALIVE
        self.relationship = Relationship.NEUTRAL
        self.track_id = track
        self.world_cx = x
        self.world_cy = y
        self.memory_class = "monster" if kind is ObjectType.MONSTER else "player"


class _State:
    def __init__(self) -> None:
        self.objects = self
        self._rows = [
            _Body(ObjectType.PLAYER, 11, 11, 1),
            _Body(ObjectType.MONSTER, 14, 10, 2),
        ]

    def all_objects(self) -> list:
        return list(self._rows)


class _Board:
    def __init__(self, party: bool) -> None:
        self.scratch = {"party_player_ring": True} if party else {}


def test_solo_click_keeps_only_living_centers() -> None:
    origin = WorldOrigin(x=10, y=10)
    tiles = click_bodies(_State(), origin, _Board(False))
    assert (11, 11) in tiles
    assert (14, 10) in tiles
    assert (12, 11) not in tiles
    assert (15, 10) not in tiles
    assert (10, 10) not in tiles


def test_party_click_closes_the_tiles_touching_a_player() -> None:
    origin = WorldOrigin(x=10, y=10)
    tiles = click_bodies(_State(), origin, _Board(True))
    assert (11, 11) in tiles
    assert (12, 11) in tiles
    assert (11, 12) in tiles
    assert (10, 10) not in tiles
    assert (14, 10) in tiles
    assert (15, 10) not in tiles


def test_world_nav_party_click_keeps_centers_only() -> None:
    origin = WorldOrigin(x=10, y=10)
    board = _Board(True)
    board.travel_purpose = "world_nav"
    tiles = click_bodies(_State(), origin, board)
    assert (11, 11) in tiles
    assert (14, 10) in tiles
    assert (12, 11) not in tiles
    assert (15, 10) not in tiles


def test_world_nav_moving_line_ignores_player_ring(monkeypatch) -> None:
    from types import SimpleNamespace

    from app._04_decision.behaviors.travel import _follow_body_click

    board = SimpleNamespace(
        scratch={"party_player_ring": True},
        travel_purpose="world_nav",
        world_origin=WorldOrigin(x=10, y=10),
        travel_hop_active=True,
        travel_destination=(12, 10),
        nav_waypoint=(12, 10),
        travel_unstick_active=False,
        travel_click_at=0.0,
    )
    monkeypatch.setattr("app._05_action.body_pose.body_is_moving", lambda: True)

    def _emit(*_a, **_k):
        return None

    monkeypatch.setattr(
        "app._04_decision.behaviors.travel._emit_click",
        _emit,
    )
    ok = _follow_body_click(
        board,
        _State(),
        _Open(),
        (12, 10),
        reason="world nav walk",
        priority=0.5,
    )
    # Player ring would close (12,10); centers-only leaves the line open.
    assert ok is True
    assert board.travel_hop_active is True


class _Open:
    def is_walkable(self, _x, _y):
        return True

    def can_step(self, _a, _b, _c, _d):
        return True


def test_a_moving_party_click_drops_when_the_line_hits_a_player(monkeypatch) -> None:
    from types import SimpleNamespace

    from app._04_decision.behaviors.travel import _follow_body_click

    # Farm travel (no world_nav purpose): ring still closes the line.
    board = SimpleNamespace(
        scratch={"party_player_ring": True},
        travel_purpose=None,
        world_origin=WorldOrigin(x=10, y=10),
        travel_hop_active=True,
        travel_destination=(12, 10),
        nav_waypoint=(12, 10),
        travel_unstick_active=False,
    )
    monkeypatch.setattr("app._05_action.body_pose.body_is_moving", lambda: True)
    ok = _follow_body_click(
        board,
        _State(),
        _Open(),
        (12, 10),
        reason="world nav walk",
        priority=0.5,
    )
    assert ok is False
    assert board.travel_hop_active is False


def test_search_follow_drops_party_body_on_the_line(monkeypatch) -> None:
    from types import SimpleNamespace

    from app._04_decision.behaviors.search_hop import _follow_body_click

    board = SimpleNamespace(
        scratch={"party_player_ring": True},
        world_origin=WorldOrigin(x=10, y=10),
        search_hop_active=True,
        search_destination=(12, 10),
        search_waypoint=(12, 10),
        search_click_at=0.0,
        tick_count=1,
    )
    monkeypatch.setattr("app._05_action.body_pose.body_is_moving", lambda: True)
    ok = _follow_body_click(
        board,
        _State(),
        _Open(),
        (12, 10),
        reason="search area",
        priority=0.4,
    )
    assert ok is False
    assert board.search_hop_active is False
    assert board.search_waypoint is None


def test_party_refine_clicks_other_area_when_aside_is_here(monkeypatch) -> None:
    from app._04_decision.avoidance import BodyClick, refine_party_body_click

    origin = WorldOrigin(x=10, y=10)
    planned = BodyClick(
        guide=[(10, 10), (11, 10), (12, 10)],
        waypoint=(12, 10),
        click=(11, 10),
        note="a body blocks the guide line, click steps aside",
    )
    board = _Board(True)

    def _alt_plan(_terrain, _origin, _goal, bodies, **_kw):
        assert (11, 10) in bodies
        return BodyClick(
            guide=[(10, 10), (10, 11), (12, 11), (12, 10)],
            waypoint=(12, 10),
            click=(12, 11),
            note="line is clear, click is the hop toward the waypoint",
        )

    monkeypatch.setattr(
        "app._04_decision.avoidance.plan_body_click",
        _alt_plan,
    )
    alt = refine_party_body_click(
        _Open(),
        origin,
        (12, 10),
        {(11, 11)},
        planned,
        board,
    )
    assert alt.click == (12, 11)
    assert alt.note == "party body nearby, click other area"


def test_party_refine_keeps_a_clear_one_tile_guide_hop() -> None:
    """Door-front hop at dist=1 must not be treated as a stuck aside."""
    from app._04_decision.avoidance import BodyClick, refine_party_body_click

    planned = BodyClick(
        guide=[(666, 1249), (666, 1248), (676, 1249)],
        waypoint=(676, 1249),
        click=(666, 1248),
        note="line is clear, click is the hop toward the waypoint",
    )
    alt = refine_party_body_click(
        _Open(),
        WorldOrigin(x=666, y=1249),
        (751, 1194),
        {(666, 1247)},
        planned,
        _Board(True),
    )
    assert alt is planned
    assert alt.click == (666, 1248)


def test_choose_body_click_rejects_a_reverse_aside(monkeypatch) -> None:
    from app._03_world.space.world_coords import WorldOrigin
    from app._04_decision import avoidance as av

    origin = WorldOrigin(x=665, y=1253)
    start = (665, 1253)
    wp = (675, 1247)
    guide = [start, (666, 1252), (666, 1251), wp]

    def _reverse_aside(*_a, **_k):
        return (661, 1255)

    monkeypatch.setattr(av, "plan_avoidance_click", _reverse_aside)
    monkeypatch.setattr(av, "_farthest_guide_click", lambda *_a, **_k: None)
    monkeypatch.setattr(av, "_adjacent_guide_step", lambda *_a, **_k: None)
    click, note = av.choose_body_click(
        _Open(),
        origin,
        start,
        guide,
        wp,
        {(667, 1250)},
        5,
    )
    assert click is None
    assert "recedes" in note


def test_choose_body_click_keeps_an_equal_distance_side_step(monkeypatch) -> None:
    """Side step that does not recede from the waypoint must still click."""
    from app._03_world.space.world_coords import WorldOrigin
    from app._04_decision import avoidance as av

    origin = WorldOrigin(x=10, y=10)
    start = (10, 10)
    wp = (20, 10)
    guide = [start, (11, 10), (12, 10), wp]
    # Same Chebyshev to wp as start (10): a lateral step around a body.
    side = (10, 11)

    def _side_aside(*_a, **_k):
        return side

    monkeypatch.setattr(av, "plan_avoidance_click", _side_aside)
    monkeypatch.setattr(av, "_farthest_guide_click", lambda *_a, **_k: None)
    monkeypatch.setattr(av, "_adjacent_guide_step", lambda *_a, **_k: None)
    monkeypatch.setattr(
        av,
        "_click_allowed",
        lambda *_a, **_k: True,
    )
    click, note = av.choose_body_click(
        _Open(),
        origin,
        start,
        guide,
        wp,
        {(11, 10)},
        5,
    )
    assert click == side
    assert "steps aside" in note


def test_party_refine_rejects_a_reverse_other_area(monkeypatch) -> None:
    from app._04_decision.avoidance import BodyClick, refine_party_body_click

    planned = BodyClick(
        guide=[(666, 1249), (666, 1248), (676, 1249)],
        waypoint=(676, 1249),
        click=(665, 1250),
        note="a body blocks the guide line, click steps aside",
    )

    def _reverse_plan(_terrain, _origin, _goal, bodies, **_kw):
        assert (665, 1250) in bodies
        return BodyClick(
            guide=[(666, 1249), (665, 1250), (662, 1250)],
            waypoint=(676, 1249),
            click=(662, 1250),
            note="a body blocks the guide line, click steps aside",
        )

    monkeypatch.setattr(
        "app._04_decision.avoidance.plan_body_click",
        _reverse_plan,
    )
    alt = refine_party_body_click(
        _Open(),
        WorldOrigin(x=666, y=1249),
        (751, 1194),
        {(666, 1248)},
        planned,
        _Board(True),
    )
    assert alt.click is None
    assert alt.note == "party body nearby, no other area"


def test_solo_refine_keeps_the_aside_click() -> None:
    from app._04_decision.avoidance import BodyClick, refine_party_body_click

    planned = BodyClick(
        guide=[(10, 10), (11, 10)],
        waypoint=(12, 10),
        click=(11, 10),
        note="a body blocks the guide line, click steps aside",
    )
    alt = refine_party_body_click(
        _Open(),
        WorldOrigin(x=10, y=10),
        (12, 10),
        {(11, 11)},
        planned,
        _Board(False),
    )
    assert alt is planned
    assert alt.click == (11, 10)


def test_loot_crowded_soft_hop_uses_centers_only(monkeypatch) -> None:
    from types import SimpleNamespace

    from app._04_decision.avoidance import (
        WORLD_NAV_CROWDED_NUDGE_HOP,
        BodyClick,
        party_crowded_soft_hop,
    )

    planned = BodyClick(
        guide=[(10, 10), (11, 10), (15, 10)],
        waypoint=(15, 10),
        click=None,
        note="party body nearby, no other area",
    )
    board = SimpleNamespace(scratch={"party_player_ring": True})
    seen: dict = {}

    def _plan(_terrain, _origin, _goal, bodies, **kw):
        seen["bodies"] = set(bodies)
        seen["max_hop"] = kw.get("max_hop")
        return BodyClick(
            guide=list(planned.guide),
            waypoint=planned.waypoint,
            click=(11, 10),
            note="line is clear, click is the hop toward the waypoint",
        )

    monkeypatch.setattr("app._04_decision.avoidance.plan_body_click", _plan)
    monkeypatch.setattr(
        "app._04_decision.avoidance.collect_body_tiles",
        lambda *_a, **_k: {(12, 10)},
    )
    monkeypatch.setattr(
        "app._04_decision.avoidance.travel_max_hop",
        lambda: 5,
    )
    out = party_crowded_soft_hop(
        _Open(),
        WorldOrigin(x=10, y=10),
        (15, 10),
        planned,
        object(),
        board,
        note="loot crowded, soft hop",
    )
    assert out.click == (11, 10)
    assert out.note == "loot crowded, soft hop"
    assert seen["bodies"] == {(12, 10)}
    assert seen["max_hop"] == WORLD_NAV_CROWDED_NUDGE_HOP


def test_loot_line_fail_nullifies_click_then_soft_hops(monkeypatch) -> None:
    """Execute withheld reason=line: drop planned click, then centers-only soft."""
    from types import SimpleNamespace

    from app._04_decision.avoidance import (
        BodyClick,
        party_crowded_soft_hop,
    )

    ring_blocked = BodyClick(
        guide=[(10, 10), (12, 10), (15, 10)],
        waypoint=(15, 10),
        click=(12, 10),
        note="line is clear, click is the hop toward the waypoint",
    )
    # Same as loot_hop after loot_force_soft: clear click so soft hop runs.
    forced = BodyClick(
        guide=list(ring_blocked.guide),
        waypoint=ring_blocked.waypoint,
        click=None,
        note="loot line failed, soft hop",
    )
    board = SimpleNamespace(scratch={"party_player_ring": True})
    seen: dict = {}

    def _plan(_terrain, _origin, _goal, bodies, **kw):
        seen["bodies"] = set(bodies)
        return BodyClick(
            guide=list(forced.guide),
            waypoint=forced.waypoint,
            click=(11, 10),
            note="soft",
        )

    monkeypatch.setattr("app._04_decision.avoidance.plan_body_click", _plan)
    monkeypatch.setattr(
        "app._04_decision.avoidance.collect_body_tiles",
        lambda *_a, **_k: {(12, 10)},
    )
    monkeypatch.setattr(
        "app._04_decision.avoidance.travel_max_hop",
        lambda: 5,
    )
    assert party_crowded_soft_hop(
        _Open(),
        WorldOrigin(x=10, y=10),
        (15, 10),
        ring_blocked,
        object(),
        board,
    ).click == (12, 10)  # soft hop no-ops when click already set
    out = party_crowded_soft_hop(
        _Open(),
        WorldOrigin(x=10, y=10),
        (15, 10),
        forced,
        object(),
        board,
        note="loot crowded, soft hop",
    )
    assert out.click == (11, 10)
    assert seen["bodies"] == {(12, 10)}


def test_world_nav_crowded_nudge_uses_centers_only(monkeypatch) -> None:
    from types import SimpleNamespace

    from app._04_decision.avoidance import (
        WORLD_NAV_CROWDED_NUDGE_HOP,
        BodyClick,
        world_nav_crowded_nudge,
    )

    planned = BodyClick(
        guide=[(10, 10), (11, 10), (15, 10)],
        waypoint=(15, 10),
        click=None,
        note="window has no safe click",
    )
    board = SimpleNamespace(
        scratch={"party_player_ring": True},
        travel_purpose="world_nav",
    )
    seen: dict = {}

    def _plan(_terrain, _origin, _goal, bodies, **kw):
        seen["bodies"] = set(bodies)
        seen["max_hop"] = kw.get("max_hop")
        return BodyClick(
            guide=list(planned.guide),
            waypoint=planned.waypoint,
            click=(11, 10),
            note="line is clear, click is the hop toward the waypoint",
        )

    monkeypatch.setattr("app._04_decision.avoidance.plan_body_click", _plan)
    monkeypatch.setattr(
        "app._04_decision.avoidance.collect_body_tiles",
        lambda *_a, **_k: {(12, 10), (14, 10)},
    )
    monkeypatch.setattr(
        "app._04_decision.avoidance.travel_max_hop",
        lambda: 5,
    )
    out = world_nav_crowded_nudge(
        _Open(),
        WorldOrigin(x=10, y=10),
        (15, 10),
        planned,
        object(),
        board,
    )
    assert out.click == (11, 10)
    assert out.note == "world_nav crowded, soft hop"
    assert seen["bodies"] == {(12, 10), (14, 10)}
    assert seen["max_hop"] == WORLD_NAV_CROWDED_NUDGE_HOP


def test_world_nav_crowded_nudge_skips_non_world_nav() -> None:
    from types import SimpleNamespace

    from app._04_decision.avoidance import BodyClick, world_nav_crowded_nudge

    planned = BodyClick(
        guide=[(10, 10), (11, 10)],
        waypoint=(12, 10),
        click=None,
        note="window has no safe click",
    )
    board = SimpleNamespace(
        scratch={"party_player_ring": True},
        travel_purpose="farm",
    )
    out = world_nav_crowded_nudge(
        _Open(),
        WorldOrigin(x=10, y=10),
        (12, 10),
        planned,
        object(),
        board,
    )
    assert out is planned


def test_world_nav_crowded_nudge_rejects_reverse(monkeypatch) -> None:
    from types import SimpleNamespace

    from app._04_decision.avoidance import BodyClick, world_nav_crowded_nudge

    planned = BodyClick(
        guide=[(10, 10), (11, 10), (15, 10)],
        waypoint=(15, 10),
        click=None,
        note="party body nearby, no other area",
    )
    board = SimpleNamespace(
        scratch={"party_player_ring": True},
        travel_purpose="world_nav",
    )

    def _reverse(_terrain, _origin, _goal, _bodies, **_kw):
        return BodyClick(
            guide=list(planned.guide),
            waypoint=planned.waypoint,
            click=(9, 10),
            note="a body blocks the guide line, click steps aside",
        )

    monkeypatch.setattr("app._04_decision.avoidance.plan_body_click", _reverse)
    monkeypatch.setattr(
        "app._04_decision.avoidance.collect_body_tiles",
        lambda *_a, **_k: {(12, 10)},
    )
    monkeypatch.setattr(
        "app._04_decision.avoidance.travel_max_hop",
        lambda: 5,
    )
    out = world_nav_crowded_nudge(
        _Open(),
        WorldOrigin(x=10, y=10),
        (15, 10),
        planned,
        object(),
        board,
    )
    assert out is planned
    assert out.click is None
