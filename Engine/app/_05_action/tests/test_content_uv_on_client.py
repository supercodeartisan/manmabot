"""Client-frame UV gate for travel hops (no desktop-outside mouse moves)."""
from __future__ import annotations

from app._05_action.coordinates import content_uv_on_client, game_to_screen
from app._05_action.window_bounds import WindowBounds


def test_content_uv_on_client_accepts_frame() -> None:
    assert content_uv_on_client(0.0, 0.0) is True
    assert content_uv_on_client(0.5, 0.5) is True
    assert content_uv_on_client(1.0, 1.0) is True


def test_content_uv_on_client_rejects_outside() -> None:
    assert content_uv_on_client(-0.1, 0.5) is False
    assert content_uv_on_client(0.5, 1.2) is False
    assert content_uv_on_client(1.2, 0.4) is False


def test_game_to_screen_maps_uv_inside_bounds() -> None:
    bounds = WindowBounds(left=100, top=50, width=800, height=600)
    assert bounds.valid
    assert game_to_screen(0.0, 0.0, bounds) == (100, 50)
    assert game_to_screen(1.0, 1.0, bounds) == (900, 650)


def test_game_to_screen_keeps_absolute_desktop_pixels() -> None:
    bounds = WindowBounds(left=100, top=50, width=800, height=600)
    assert game_to_screen(2042.0, 512.0, bounds) == (2042, 512)


def test_game_to_screen_does_not_send_mixed_uv_to_desktop_origin() -> None:
    """A hop UV like (1.2, 0.4) must not become screen (1, 0)."""
    bounds = WindowBounds(left=100, top=50, width=800, height=600)
    x, y = game_to_screen(1.2, 0.4, bounds)
    assert x == 900  # clamped to right edge of client
    assert y == 50 + int(0.4 * 600)
    assert x >= int(bounds.left)
    assert y >= int(bounds.top)
