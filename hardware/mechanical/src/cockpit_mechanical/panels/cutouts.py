"""Resolve panel component placements into OpenSCAD hole specs."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from cockpit_mechanical.frame import BASE_UNIT_MM
from cockpit_mechanical.panels.constants import ThinAxis
from cockpit_mechanical.yaml_registry import load_component_definition

HoleKind = Literal["circle"]


def _parse_placement(raw: Any, *, panel_id: str) -> tuple[str, float, float]:
    if isinstance(raw, str):
        raise ValueError(
            f"Panel '{panel_id}': component entry must be a mapping with 'id' and 'at_mm', "
            f"got {raw!r}"
        )
    if not isinstance(raw, dict):
        raise ValueError(
            f"Panel '{panel_id}': component entry must be a mapping, got {type(raw).__name__}"
        )

    component_id = raw.get("id") or raw.get("component")
    if not component_id:
        raise ValueError(
            f"Panel '{panel_id}': component entry requires 'id' or 'component' field: {raw!r}"
        )

    at_mm = raw.get("at_mm")
    if not isinstance(at_mm, (list, tuple)) or len(at_mm) != 2:
        raise ValueError(
            f"Panel '{panel_id}': component '{component_id}' requires "
            f"'at_mm: [x_mm, y_mm]' from this panel's top-left corner"
        )

    x_mm, y_mm = float(at_mm[0]), float(at_mm[1])
    if x_mm < 0 or y_mm < 0:
        raise ValueError(
            f"Panel '{panel_id}': component '{component_id}' position must be non-negative, "
            f"got [{x_mm}, {y_mm}]"
        )
    return str(component_id), x_mm, y_mm


def _circle_hole_from_geometry(geometry: dict[str, Any], component_id: str) -> tuple[HoleKind, float]:
    if geometry.get("type") != "circle":
        raise ValueError(
            f"Component '{component_id}': unsupported geometry type "
            f"'{geometry.get('type')}' (supported: circle)"
        )
    radius = float(geometry.get("radius_mm", 0))
    if radius <= 0:
        raise ValueError(f"Component '{component_id}': radius_mm must be > 0, got {radius}")
    return "circle", radius


def _top_left_to_centered(
    x_mm: float,
    y_mm: float,
    *,
    width_mm: float,
    height_mm: float,
) -> tuple[float, float]:
    """Map cutout center from panel top-left coords to centered plate axes."""
    return (-width_mm / 2 + x_mm, height_mm / 2 - y_mm)


def _validate_fits(
    *,
    panel_id: str,
    component_id: str,
    x_mm: float,
    y_mm: float,
    radius_mm: float,
    width_mm: float,
    height_mm: float,
) -> None:
    if x_mm - radius_mm < 0 or x_mm + radius_mm > width_mm:
        raise ValueError(
            f"Panel '{panel_id}': component '{component_id}' hole at x={x_mm}mm "
            f"(r={radius_mm}mm) exceeds panel width {width_mm}mm"
        )
    if y_mm - radius_mm < 0 or y_mm + radius_mm > height_mm:
        raise ValueError(
            f"Panel '{panel_id}': component '{component_id}' hole at y={y_mm}mm "
            f"(r={radius_mm}mm) exceeds panel height {height_mm}mm"
        )


def resolve_component_holes(
    panel_definition: dict[str, Any],
    *,
    width_mm: float,
    height_mm: float,
    thin_axis: ThinAxis,
    components_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Return hole specs for a panel definition.

    Each hole: {kind, a, b, radius_mm} in centered plate coordinates (a, b).
  Positions in YAML are cutout centers measured from this panel's top-left corner.
    """
    del thin_axis  # all hole kinds are circles; axis mapping is in SCAD
    panel_id = str(panel_definition.get("id", "panel"))
    placements = panel_definition.get("components") or []
    if not placements:
        return []

    holes: list[dict[str, Any]] = []
    for entry in placements:
        component_id, x_mm, y_mm = _parse_placement(entry, panel_id=panel_id)
        component = load_component_definition(component_id, components_dir)
        kind, radius_mm = _circle_hole_from_geometry(component["geometry"], component_id)
        _validate_fits(
            panel_id=panel_id,
            component_id=component_id,
            x_mm=x_mm,
            y_mm=y_mm,
            radius_mm=radius_mm,
            width_mm=width_mm,
            height_mm=height_mm,
        )
        a, b = _top_left_to_centered(x_mm, y_mm, width_mm=width_mm, height_mm=height_mm)
        holes.append(
            {
                "kind": kind,
                "component_id": component_id,
                "at_mm": [x_mm, y_mm],
                "a": round(a, 3),
                "b": round(b, 3),
                "radius_mm": radius_mm,
            }
        )
    return holes


def segment_v_center_mm(
    *,
    v_offset_units: int,
    seg_span_v_units: int,
    full_span_v_units: int,
) -> float:
    """Centered plate coordinate of a segment band along the face v axis."""
    return BASE_UNIT_MM * (v_offset_units + seg_span_v_units / 2 - full_span_v_units / 2)


def holes_for_full_blank_render(
    holes: list[dict[str, Any]],
    *,
    clip_segment: bool,
    v_offset_units: int = 0,
    seg_span_v_units: int = 0,
    full_span_v_units: int = 0,
) -> list[dict[str, Any]]:
    """Map panel-local hole coords onto the full face blank used by panel_segment.

    YAML ``at_mm`` positions are relative to the panel segment's top-left corner.
    ``panel_segment`` builds the full face then clips; hole b must be offset by the
    segment band position on that face.
    """
    if not holes or not clip_segment:
        return holes

    center_v = segment_v_center_mm(
        v_offset_units=v_offset_units,
        seg_span_v_units=seg_span_v_units,
        full_span_v_units=full_span_v_units,
    )
    return [
        {**hole, "a": hole["a"], "b": round(hole["b"] + center_v, 3)}
        for hole in holes
    ]


def holes_openscad_literal(holes: list[dict[str, Any]]) -> str:
    """OpenSCAD vector literal for panel_blank/panel_segment `holes` parameter."""
    if not holes:
        return "[]"

    def _fmt(value: float) -> str:
        rounded = round(value, 3)
        if rounded == int(rounded):
            return str(int(rounded))
        return str(rounded)

    parts = [f"[{_fmt(h['a'])},{_fmt(h['b'])},{_fmt(h['radius_mm'])}]" for h in holes]
    return "[" + ", ".join(parts) + "]"
