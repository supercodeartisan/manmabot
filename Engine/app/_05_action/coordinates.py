"""Map game-frame normalized coordinates to desktop pixels."""
from __future__ import annotations

from app._05_action.window_bounds import WindowBounds


def content_uv_on_client(nx: float, ny: float) -> bool:
    """True when content UV sits inside the game client frame (0..1).

    Party travel hops that project past the view must not move the mouse;
    a mixed UV like (1.2, 0.4) used to fall into the absolute-pixel branch
    and land near the desktop origin outside the HWND.
    """
    try:
        x = float(nx)
        y = float(ny)
    except (TypeError, ValueError):
        return False
    return 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0


def game_to_screen(
    nx: float,
    ny: float,
    bounds: WindowBounds,
) -> tuple[int, int]:
    """Convert normalized game-frame coords (0-1) to desktop pixel coords.

    Absolute desktop pixels (both components > 1) pass through for callers
    that already resolved a screen point (shop / list). Anything else that
    is not a clean UV is clamped into the client so the cursor never leaves
    the HWND through this helper.
    """
    fx = float(nx)
    fy = float(ny)
    if 0.0 <= fx <= 1.0 and 0.0 <= fy <= 1.0:
        return (
            int(bounds.left + fx * bounds.width),
            int(bounds.top + fy * bounds.height),
        )
    if fx > 1.0 and fy > 1.0:
        return int(fx), int(fy)
    cx = min(1.0, max(0.0, fx))
    cy = min(1.0, max(0.0, fy))
    return (
        int(bounds.left + cx * bounds.width),
        int(bounds.top + cy * bounds.height),
    )
