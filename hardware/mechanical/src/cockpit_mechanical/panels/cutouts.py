"""Resolve panel component placements into OpenSCAD hole specs."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Literal

from cockpit_mechanical.panels.constants import SideName, ThinAxis
from cockpit_mechanical.panels.panel_coords import (
    panel_local_uv_to_centered,
    panel_uv_delta_to_centered_delta,
    segment_center_b_mm,
)
from cockpit_mechanical.yaml_registry import load_component_definition

CutoutKind = Literal["circle", "rectangle"]
MountDirection = Literal["top", "bottom", "left", "right"]

# Legacy scalar offset_mm + direction, expressed in panel-local uv (u right, v down).
_DIRECTION_UV: dict[MountDirection, tuple[float, float]] = {
    "top": (0.0, -1.0),
    "bottom": (0.0, 1.0),
    "left": (-1.0, 0.0),
    "right": (1.0, 0.0),
}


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
            f"'at_mm: [u_mm, v_mm]' from this panel's up-left corner "
            f"(+u right, +v down)"
        )

    u_mm, v_mm = float(at_mm[0]), float(at_mm[1])
    if u_mm < 0 or v_mm < 0:
        raise ValueError(
            f"Panel '{panel_id}': component '{component_id}' position must be non-negative, "
            f"got [{u_mm}, {v_mm}]"
        )
    return str(component_id), u_mm, v_mm


def _rotate_around(
    point_a: float,
    point_b: float,
    center_a: float,
    center_b: float,
    angle_deg: float,
) -> tuple[float, float]:
    if angle_deg == 0:
        return point_a, point_b
    radians = math.radians(angle_deg)
    cos_a = math.cos(radians)
    sin_a = math.sin(radians)
    da = point_a - center_a
    db = point_b - center_b
    return (
        center_a + da * cos_a - db * sin_a,
        center_b + da * sin_a + db * cos_a,
    )


def _circle_from_geometry(geometry: dict[str, Any], component_id: str) -> float:
    if geometry.get("type") != "circle":
        raise ValueError(
            f"Component '{component_id}': unsupported geometry type "
            f"'{geometry.get('type')}' (supported: circle, rectangle)"
        )
    radius = float(geometry.get("radius_mm", 0))
    if radius <= 0:
        raise ValueError(f"Component '{component_id}': radius_mm must be > 0, got {radius}")
    return radius


def _rectangle_dims_from_geometry(
    geometry: dict[str, Any],
    component_id: str,
    *,
    label: str,
) -> tuple[float, float, float]:
    if geometry.get("type") != "rectangle":
        raise ValueError(
            f"Component '{component_id}': unsupported geometry type "
            f"'{geometry.get('type')}' (supported: circle, rectangle)"
        )
    width_mm = float(geometry.get("width_mm", 0))
    height_mm = float(geometry.get("height_mm", 0))
    if width_mm <= 0 or height_mm <= 0:
        raise ValueError(
            f"Component '{component_id}' {label}: width_mm and height_mm must be > 0"
        )
    rot_component, rot_cutout = _mount_rotations(geometry)
    angle_deg = rot_component + rot_cutout
    return width_mm, height_mm, angle_deg


def _primary_rectangle_cutout(
    geometry: dict[str, Any],
    *,
    component_id: str,
    component_a: float,
    component_b: float,
    u_mm: float,
    v_mm: float,
) -> dict[str, Any]:
    width_mm, height_mm, angle_deg = _rectangle_dims_from_geometry(
        geometry,
        component_id,
        label="geometry",
    )
    return {
        "kind": "rectangle",
        "component_id": component_id,
        "at_mm": [u_mm, v_mm],
        "a": round(component_a, 3),
        "b": round(component_b, 3),
        "width_mm": width_mm,
        "height_mm": height_mm,
        "angle_deg": round(angle_deg, 3),
    }


def _mount_list(geometry: dict[str, Any], component_id: str) -> list[dict[str, Any]]:
    if "mounts" in geometry:
        mounts = geometry["mounts"]
        if not isinstance(mounts, list):
            raise ValueError(f"Component '{component_id}': mounts must be a list")
        return mounts

    legacy = geometry.get("mount")
    return [legacy] if legacy else []


def _mount_direction(mount: dict[str, Any], component_id: str, index: int) -> MountDirection:
    direction = str(mount.get("direction", "top")).lower()
    if direction not in _DIRECTION_UV:
        raise ValueError(
            f"Component '{component_id}' mount[{index}]: direction must be one of "
            f"{', '.join(_DIRECTION_UV)}, got '{direction}'"
        )
    return direction  # type: ignore[return-value]


def _mount_offset_uv(mount: dict[str, Any], component_id: str, index: int) -> tuple[float, float]:
    """Return mount offset from component center in panel-local uv (+u right, +v down)."""
    raw = mount.get("offset_mm")
    if raw is None:
        raise ValueError(
            f"Component '{component_id}' mount[{index}]: requires offset_mm: [u_mm, v_mm]"
        )

    if isinstance(raw, (list, tuple)):
        if len(raw) != 2:
            raise ValueError(
                f"Component '{component_id}' mount[{index}]: offset_mm must be [u_mm, v_mm]"
            )
        return float(raw[0]), float(raw[1])

    if isinstance(raw, (int, float)):
        direction = _mount_direction(mount, component_id, index)
        du, dv = _DIRECTION_UV[direction]
        distance = float(raw)
        if distance < 0:
            raise ValueError(
                f"Component '{component_id}' mount[{index}]: scalar offset_mm must be >= 0"
            )
        return du * distance, dv * distance

    raise ValueError(
        f"Component '{component_id}' mount[{index}]: offset_mm must be [u_mm, v_mm] or a number "
        f"(legacy direction + distance)"
    )


def _mount_rotations(mount: dict[str, Any]) -> tuple[float, float]:
    rot_component = mount.get("rotation_at_component_deg")
    rot_cutout = mount.get("rotation_at_cutout_deg")

    if rot_component is None and "rotation_deg" in mount:
        rot_component = mount["rotation_deg"]
    if rot_component is None:
        rot_component = 0
    if rot_cutout is None:
        rot_cutout = 0

    return float(rot_component), float(rot_cutout)


def _rectangle_mount_cutout(
    mount: dict[str, Any],
    *,
    side: SideName,
    component_id: str,
    index: int,
    component_a: float,
    component_b: float,
) -> dict[str, Any]:
    if mount.get("type") != "rectangle":
        raise ValueError(
            f"Component '{component_id}' mount[{index}]: unsupported type "
            f"'{mount.get('type')}' (supported: rectangle)"
        )

    width_mm = float(mount.get("width_mm", 0))
    height_mm = float(mount.get("height_mm", 0))
    if width_mm <= 0 or height_mm <= 0:
        raise ValueError(
            f"Component '{component_id}' mount[{index}]: width_mm and height_mm must be > 0"
        )

    du_mm, dv_mm = _mount_offset_uv(mount, component_id, index)
    rot_component_deg, rot_cutout_deg = _mount_rotations(mount)

    delta_a, delta_b = panel_uv_delta_to_centered_delta(side, du_mm, dv_mm)
    offset_a, offset_b = _rotate_around(
        delta_a,
        delta_b,
        0.0,
        0.0,
        rot_component_deg,
    )
    cutout_a = component_a + offset_a
    cutout_b = component_b + offset_b
    angle_deg = rot_component_deg + rot_cutout_deg

    return {
        "kind": "rectangle",
        "mount_index": index,
        "description": mount.get("description"),
        "a": round(cutout_a, 3),
        "b": round(cutout_b, 3),
        "width_mm": width_mm,
        "height_mm": height_mm,
        "angle_deg": round(angle_deg, 3),
        "offset_mm": [round(du_mm, 3), round(dv_mm, 3)],
        "rotation_at_component_deg": rot_component_deg,
        "rotation_at_cutout_deg": rot_cutout_deg,
    }


def _validate_circle_fits(
    *,
    panel_id: str,
    component_id: str,
    u_mm: float,
    v_mm: float,
    radius_mm: float,
    width_mm: float,
    height_mm: float,
) -> None:
    if u_mm - radius_mm < 0 or u_mm + radius_mm > width_mm:
        raise ValueError(
            f"Panel '{panel_id}': component '{component_id}' hole at u={u_mm}mm "
            f"(r={radius_mm}mm) exceeds panel width {width_mm}mm"
        )
    if v_mm - radius_mm < 0 or v_mm + radius_mm > height_mm:
        raise ValueError(
            f"Panel '{panel_id}': component '{component_id}' hole at v={v_mm}mm "
            f"(r={radius_mm}mm) exceeds panel height {height_mm}mm"
        )


def _validate_rectangle_fits(
    *,
    panel_id: str,
    component_id: str,
    mount_index: int,
    rect_a: float,
    rect_b: float,
    width_mm: float,
    height_mm: float,
    angle_deg: float,
    panel_width_mm: float,
    panel_height_mm: float,
) -> None:
    half_w = width_mm / 2
    half_h = height_mm / 2
    radians = math.radians(angle_deg)
    cos_a = abs(math.cos(radians))
    sin_a = abs(math.sin(radians))
    extent_a = half_w * cos_a + half_h * sin_a
    extent_b = half_w * sin_a + half_h * cos_a

    min_a = -panel_width_mm / 2
    max_a = panel_width_mm / 2
    min_b = -panel_height_mm / 2
    max_b = panel_height_mm / 2

    label = f"{component_id}' mount[{mount_index}]"
    if rect_a - extent_a < min_a or rect_a + extent_a > max_a:
        raise ValueError(
            f"Panel '{panel_id}': component '{label}' rectangle exceeds panel width "
            f"{panel_width_mm}mm"
        )
    if rect_b - extent_b < min_b or rect_b + extent_b > max_b:
        raise ValueError(
            f"Panel '{panel_id}': component '{label}' rectangle exceeds panel height "
            f"{panel_height_mm}mm"
        )


def _mount_cutouts_from_geometry(
    geometry: dict[str, Any],
    component_id: str,
    *,
    side: SideName,
    component_a: float,
    component_b: float,
) -> list[dict[str, Any]]:
    cutouts: list[dict[str, Any]] = []
    for index, mount in enumerate(_mount_list(geometry, component_id)):
        if not isinstance(mount, dict):
            raise ValueError(
                f"Component '{component_id}' mount[{index}] must be a mapping, "
                f"got {type(mount).__name__}"
            )
        cutouts.append(
            _rectangle_mount_cutout(
                mount,
                side=side,
                component_id=component_id,
                index=index,
                component_a=component_a,
                component_b=component_b,
            )
        )
    return cutouts


def _append_mount_cutouts(
    cutouts: list[dict[str, Any]],
    *,
    geometry: dict[str, Any],
    component_id: str,
    side: SideName,
    component_a: float,
    component_b: float,
    u_mm: float,
    v_mm: float,
    panel_id: str,
    panel_width_mm: float,
    panel_height_mm: float,
) -> None:
    for index, mount in enumerate(
        _mount_cutouts_from_geometry(
            geometry,
            component_id,
            side=side,
            component_a=component_a,
            component_b=component_b,
        )
    ):
        _validate_rectangle_fits(
            panel_id=panel_id,
            component_id=component_id,
            mount_index=mount.get("mount_index", index),
            rect_a=mount["a"],
            rect_b=mount["b"],
            width_mm=mount["width_mm"],
            height_mm=mount["height_mm"],
            angle_deg=mount["angle_deg"],
            panel_width_mm=panel_width_mm,
            panel_height_mm=panel_height_mm,
        )
        cutouts.append({**mount, "component_id": component_id, "at_mm": [u_mm, v_mm]})


def _cutouts_from_component(
    component: dict[str, Any],
    *,
    side: SideName,
    component_id: str,
    panel_id: str,
    u_mm: float,
    v_mm: float,
    panel_width_mm: float,
    panel_height_mm: float,
) -> list[dict[str, Any]]:
    geometry = component["geometry"]
    geom_type = geometry.get("type")

    component_a, component_b = panel_local_uv_to_centered(
        side,
        u_mm,
        v_mm,
        width_mm=panel_width_mm,
        height_mm=panel_height_mm,
    )
    cutouts: list[dict[str, Any]] = []

    if geom_type == "circle":
        radius_mm = _circle_from_geometry(geometry, component_id)
        _validate_circle_fits(
            panel_id=panel_id,
            component_id=component_id,
            u_mm=u_mm,
            v_mm=v_mm,
            radius_mm=radius_mm,
            width_mm=panel_width_mm,
            height_mm=panel_height_mm,
        )
        cutouts.append(
            {
                "kind": "circle",
                "component_id": component_id,
                "at_mm": [u_mm, v_mm],
                "a": round(component_a, 3),
                "b": round(component_b, 3),
                "radius_mm": radius_mm,
            }
        )
    elif geom_type == "rectangle":
        primary = _primary_rectangle_cutout(
            geometry,
            component_id=component_id,
            component_a=component_a,
            component_b=component_b,
            u_mm=u_mm,
            v_mm=v_mm,
        )
        _validate_rectangle_fits(
            panel_id=panel_id,
            component_id=component_id,
            mount_index=0,
            rect_a=primary["a"],
            rect_b=primary["b"],
            width_mm=primary["width_mm"],
            height_mm=primary["height_mm"],
            angle_deg=primary["angle_deg"],
            panel_width_mm=panel_width_mm,
            panel_height_mm=panel_height_mm,
        )
        cutouts.append(primary)
    else:
        raise ValueError(
            f"Component '{component_id}': unsupported geometry type "
            f"'{geom_type}' (supported: circle, rectangle)"
        )

    _append_mount_cutouts(
        cutouts,
        geometry=geometry,
        component_id=component_id,
        side=side,
        component_a=component_a,
        component_b=component_b,
        u_mm=u_mm,
        v_mm=v_mm,
        panel_id=panel_id,
        panel_width_mm=panel_width_mm,
        panel_height_mm=panel_height_mm,
    )

    return cutouts


def resolve_component_holes(
    panel_definition: dict[str, Any],
    *,
    side: SideName,
    width_mm: float,
    height_mm: float,
    thin_axis: ThinAxis,
    components_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Return cutout specs for a panel definition.

    Each entry uses centered plate coordinates (a, b). YAML ``at_mm`` is the
    component center in panel-local mm from the up-left corner (+u right, +v
    down). Mount ``offset_mm`` uses the same panel-local frame relative to the
    component center.
    """
    del thin_axis
    panel_id = str(panel_definition.get("id", "panel"))
    placements = panel_definition.get("components") or []
    if not placements:
        return []

    cutouts: list[dict[str, Any]] = []
    for entry in placements:
        component_id, u_mm, v_mm = _parse_placement(entry, panel_id=panel_id)
        component = load_component_definition(component_id, components_dir)
        cutouts.extend(
            _cutouts_from_component(
                component,
                side=side,
                component_id=component_id,
                panel_id=panel_id,
                u_mm=u_mm,
                v_mm=v_mm,
                panel_width_mm=width_mm,
                panel_height_mm=height_mm,
            )
        )
    return cutouts


def segment_v_center_mm(
    *,
    v_offset_units: int,
    seg_span_v_units: int,
    full_span_v_units: int,
) -> float:
    """Centered plate b coordinate of a segment band (v_offset measured from face top)."""
    return segment_center_b_mm(
        v_offset_units=v_offset_units,
        seg_span_v_units=seg_span_v_units,
        full_span_v_units=full_span_v_units,
    )


def holes_for_full_blank_render(
    holes: list[dict[str, Any]],
    *,
    clip_segment: bool,
    v_offset_units: int = 0,
    seg_span_v_units: int = 0,
    full_span_v_units: int = 0,
) -> list[dict[str, Any]]:
    """Map panel-local cutout coords onto the full face blank used by panel_segment."""
    if not holes or not clip_segment:
        return holes

    segment_center_b = segment_center_b_mm(
        v_offset_units=v_offset_units,
        seg_span_v_units=seg_span_v_units,
        full_span_v_units=full_span_v_units,
    )
    return [
        {**hole, "a": hole["a"], "b": round(hole["b"] + segment_center_b, 3)}
        for hole in holes
    ]


def _fmt_num(value: float) -> str:
    rounded = round(value, 3)
    if rounded == int(rounded):
        return str(int(rounded))
    return str(rounded)


def circle_holes_openscad_literal(holes: list[dict[str, Any]]) -> str:
    circles = [hole for hole in holes if hole.get("kind") == "circle"]
    if not circles:
        return "[]"
    parts = [
        f"[{_fmt_num(h['a'])},{_fmt_num(h['b'])},{_fmt_num(h['radius_mm'])}]" for h in circles
    ]
    return "[" + ", ".join(parts) + "]"


def rect_holes_openscad_literal(holes: list[dict[str, Any]]) -> str:
    rects = [hole for hole in holes if hole.get("kind") == "rectangle"]
    if not rects:
        return "[]"
    parts = [
        (
            f"[{_fmt_num(h['a'])},{_fmt_num(h['b'])},"
            f"{_fmt_num(h['width_mm'])},{_fmt_num(h['height_mm'])},"
            f"{_fmt_num(h['angle_deg'])}]"
        )
        for h in rects
    ]
    return "[" + ", ".join(parts) + "]"


def cutout_openscad_literals(holes: list[dict[str, Any]]) -> tuple[str, str]:
    """Return OpenSCAD literals for circle holes and rectangle cutouts."""
    return circle_holes_openscad_literal(holes), rect_holes_openscad_literal(holes)


def holes_openscad_literal(holes: list[dict[str, Any]]) -> str:
    """Backward-compatible alias for circle holes only."""
    return circle_holes_openscad_literal(holes)
