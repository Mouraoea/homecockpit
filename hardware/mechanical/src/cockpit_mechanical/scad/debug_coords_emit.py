"""Emit debug coordinate frames for assembly preview."""

from __future__ import annotations

from typing import Any

from cockpit_mechanical.frame import BASE_UNIT_MM
from cockpit_mechanical.panels.constants import SideName, ThinAxis
from cockpit_mechanical.panels.panel_coords import panel_local_uv_to_centered


def _fmt_num(value: float) -> str:
    rounded = round(value, 3)
    if rounded == int(rounded):
        return str(int(rounded))
    return str(rounded)


def plate_ab_to_world_delta(thin_axis: ThinAxis, a: float, b: float) -> tuple[float, float, float]:
    if thin_axis == "y":
        return (a, 0.0, b)
    if thin_axis == "x":
        return (0.0, a, b)
    return (a, b, 0.0)


def world_position_for_panel_uv(
    inst: dict[str, Any],
    u_mm: float,
    v_mm: float,
) -> list[float]:
    """Map panel-local uv (segment-relative) to a world position in the assembly."""
    side: SideName = inst["side"]
    thin_axis: ThinAxis = inst["thin_axis"]
    span_u, full_span_v = inst["span_units"]
    face_w = float(span_u) * BASE_UNIT_MM
    face_h = float(inst.get("full_span_v_units", full_span_v)) * BASE_UNIT_MM
    v_on_face = float(inst.get("v_offset_units", 0)) * BASE_UNIT_MM + v_mm

    a, b = panel_local_uv_to_centered(
        side,
        u_mm,
        v_on_face,
        width_mm=face_w,
        height_mm=face_h,
    )
    dx, dy, dz = plate_ab_to_world_delta(thin_axis, a, b)
    px, py, pz = inst["position"]
    return [
        round(px + dx, 3),
        round(py + dy, 3),
        round(pz + dz, 3),
    ]


def debug_frames_for_panel(inst: dict[str, Any]) -> list[dict[str, Any]]:
    """Return debug frame specs for panel origin and each component placement."""
    side = inst["side"]
    frames: list[dict[str, Any]] = [
        {
            "label": f"{inst['id']}_origin",
            "side": side,
            "position": world_position_for_panel_uv(inst, 0.0, 0.0),
        }
    ]

    seen: set[tuple[float, float]] = {(0.0, 0.0)}
    for hole in inst.get("component_holes") or []:
        if hole.get("kind") != "circle":
            continue
        at_mm = hole.get("at_mm")
        if not isinstance(at_mm, (list, tuple)) or len(at_mm) != 2:
            continue
        key = (float(at_mm[0]), float(at_mm[1]))
        if key in seen:
            continue
        seen.add(key)
        component_id = hole.get("component_id", "component")
        frames.append(
            {
                "label": f"{inst['id']}_{component_id}",
                "side": side,
                "position": world_position_for_panel_uv(inst, key[0], key[1]),
            }
        )
    return frames


def normalize_debug_settings(preview_settings: dict[str, Any] | None) -> dict[str, Any]:
    raw = (preview_settings or {}).get("debug_coords") or {}
    if isinstance(raw, bool):
        return {"enabled": raw, "axis_length_mm": 15.0, "axis_radius_mm": 0.6}
    return {
        "enabled": bool(raw.get("enabled", False)),
        "axis_length_mm": float(raw.get("axis_length_mm", 15)),
        "axis_radius_mm": float(raw.get("axis_radius_mm", 0.6)),
    }


def emit_debug_frame_lines(
    frames: list[dict[str, Any]],
    *,
    axis_length_mm: float,
    axis_radius_mm: float,
) -> list[str]:
    lines: list[str] = []
    for frame in frames:
        x, y, z = frame["position"]
        side = frame["side"]
        lines.extend(
            [
                f"    // debug frame: {frame['label']}",
                f"    translate([{_fmt_num(x)}, {_fmt_num(y)}, {_fmt_num(z)}])",
                "      debug_panel_uv_frame(",
                f'        side="{side}",',
                f"        length={_fmt_num(axis_length_mm)},",
                f"        r={_fmt_num(axis_radius_mm)},",
                "      );",
            ]
        )
    return lines
