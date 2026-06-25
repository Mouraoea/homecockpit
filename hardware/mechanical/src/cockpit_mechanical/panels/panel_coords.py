"""Panel-local coordinate conventions for exterior-facing plates."""

from __future__ import annotations

from cockpit_mechanical.frame import BASE_UNIT_MM
from cockpit_mechanical.panels.constants import SideName


def panel_local_uv_to_centered(
    side: SideName,
    u_mm: float,
    v_mm: float,
    *,
    width_mm: float,
    height_mm: float,
) -> tuple[float, float]:
    """Map panel exterior (u, v) to OpenSCAD plate axes (a, b).

    Origin at the up-left corner when viewed from outside the module.
    +u points right on the panel; +v points down (top to bottom).

    Bottom face (viewed from below): origin at global X = panel width (right edge);
    +u points toward global -X. +v is unchanged (down on the panel).

    Left/right faces: horizontal axis mirrored in the XZ plane (flip plate Y).
    """
    half_w = width_mm / 2
    half_h = height_mm / 2

    if side in ("front", "right", "top"):
        return (-half_w + u_mm, half_h - v_mm)
    if side in ("back", "left", "bottom"):
        return (half_w - u_mm, half_h - v_mm)
    raise ValueError(f"Unknown side: {side}")


def panel_uv_delta_to_centered_delta(side: SideName, du_mm: float, dv_mm: float) -> tuple[float, float]:
    """Map a panel-local offset vector to centered (a, b) deltas."""
    if side in ("front", "right", "top"):
        return du_mm, -dv_mm
    if side in ("back", "left", "bottom"):
        return -du_mm, -dv_mm
    raise ValueError(f"Unknown side: {side}")


def segment_center_b_mm(
    *,
    v_offset_units: int,
    seg_span_v_units: int,
    full_span_v_units: int,
) -> float:
    """Centered plate b coordinate of a segment band (v_offset measured from face top)."""
    unit = BASE_UNIT_MM
    full_height_mm = full_span_v_units * unit
    seg_height_mm = seg_span_v_units * unit
    offset_mm = v_offset_units * unit
    return full_height_mm / 2 - offset_mm - seg_height_mm / 2
