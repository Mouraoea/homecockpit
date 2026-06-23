"""HomeRacker rectangular frame topology (C-B-C / connector-beam-connector)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any, Literal

from hr_support_split import split_support_units

BASE_UNIT_MM = 15
Axis = Literal["x", "y", "z"]


@dataclass(frozen=True)
class Dimensions:
    width: int
    depth: int
    height: int

    def validate(self) -> None:
        for name, value in (("width", self.width), ("depth", self.depth), ("height", self.height)):
            if value < 3:
                raise ValueError(f"{name} must be >= 3 HR units (got {value})")

    @property
    def width_mm(self) -> float:
        return self.width * BASE_UNIT_MM

    @property
    def depth_mm(self) -> float:
        return self.depth * BASE_UNIT_MM

    @property
    def height_mm(self) -> float:
        return self.height * BASE_UNIT_MM


def face_edge_beam_units(span: int) -> int:
    """Beam length between corner connectors on a face spanning `span` units."""
    return span - 2


def build_face_topology(face_width: int, face_height: int) -> dict[str, int]:
    """2D C-B-C face counts (planning / documentation)."""
    w_beam = face_edge_beam_units(face_width)
    h_beam = face_edge_beam_units(face_height)
    return {
        "connector_2d2w": 4,
        f"support_{w_beam}u": 2,
        f"support_{h_beam}u": 2,
    }


def _corner_xy(width: int, depth: int) -> list[tuple[float, float, str]]:
    u = BASE_UNIT_MM
    return [
        (u / 2, u / 2, "fl"),
        (width * u - u / 2, u / 2, "fr"),
        (u / 2, depth * u - u / 2, "bl"),
        (width * u - u / 2, depth * u - u / 2, "br"),
    ]


# 3D3W connector orientations so arms align with frame edges at each corner.
_CONNECTOR_ROTATIONS: dict[tuple[str, str], list[int]] = {
    ("fl", "bottom"): [0, 0, 0],
    ("fl", "top"): [0, 90, 0],
    ("fr", "bottom"): [0, -90, 0],
    ("fr", "top"): [0, 180, 0],
    ("bl", "bottom"): [90, 0, 0],
    ("bl", "top"): [180, 0, 0],
    ("br", "bottom"): [0, 0, 180],
    ("br", "top"): [-90, 0, -180],
}

_ROTATION_WIDTH_BEAM = [0, 0, 90]
_ROTATION_DEPTH_BEAM = [0, 0, 0]
_ROTATION_VERTICAL_BEAM = [90, 0, 0]

_SPLICE_CONNECTOR_ROTATION: dict[Axis, list[int]] = {
    # 1D2W default arms are +Z / -Z; rotate to align with each beam axis.
    "x": [0, 90, 0],
    "y": [90, 0, 0],
    "z": [0, 0, 0],
}


def _connector_rotation(corner: str, layer: str) -> list[int]:
    key = (corner, layer)
    if key not in _CONNECTOR_ROTATIONS:
        raise KeyError(f"No connector rotation for corner={corner} layer={layer}")
    return list(_CONNECTOR_ROTATIONS[key])


def _splice_connector_rotation(axis: Axis) -> list[int]:
    return list(_SPLICE_CONNECTOR_ROTATION[axis])


def _beam_bounds(
    axis: Axis,
    width: int,
    depth: int,
    height: int,
) -> tuple[float, float]:
    """Return (lo, hi) world-coordinate bounds along `axis` for an interior frame beam."""
    u = BASE_UNIT_MM
    if axis == "x":
        return (u, width * u - u)
    if axis == "y":
        return (u, depth * u - u)
    if axis == "z":
        return (u, height * u - u)
    raise ValueError(f"Unknown axis: {axis}")


def _world_position(
    axis: Axis,
    beam_lo: float,
    anchor: tuple[float, float, float],
    offset_units: float,
) -> list[float]:
    u = BASE_UNIT_MM
    cx, cy, cz = anchor
    coord = beam_lo + offset_units * u
    if axis == "x":
        return [coord, cy, cz]
    if axis == "y":
        return [cx, coord, cz]
    return [cx, cy, coord]


def _emit_support_run(
    id_prefix: str,
    total_units: int,
    anchor: tuple[float, float, float],
    rotation: list[int],
    axis: Axis,
    width: int,
    depth: int,
    height: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Emit support segment(s) and optional 1D2W inline splice connectors for one beam."""
    segments = split_support_units(total_units)
    beam_lo, beam_hi = _beam_bounds(axis, width, depth, height)

    split_info: dict[str, Any] = {
        "total_units": total_units,
        "segments": segments,
        "splice_connectors": max(0, len(segments) - 1),
    }

    if len(segments) == 1:
        offset = total_units / 2
        return (
            [
                {
                    "id": id_prefix,
                    "type": "support",
                    "units": segments[0],
                    "position": _world_position(axis, beam_lo, anchor, offset),
                    "rotation": list(rotation),
                }
            ],
            split_info,
        )

    instances: list[dict[str, Any]] = []
    pos_units = 0.0
    for index, segment_units in enumerate(segments):
        center_offset = pos_units + segment_units / 2
        instances.append(
            {
                "id": f"{id_prefix}_s{index}",
                "type": "support",
                "units": segment_units,
                "position": _world_position(axis, beam_lo, anchor, center_offset),
                "rotation": list(rotation),
            }
        )
        pos_units += segment_units
        if index < len(segments) - 1:
            joint_offset = pos_units + 0.5
            instances.append(
                {
                    "id": f"{id_prefix}_j{index}",
                    "type": "connector",
                    "dimensions": 1,
                    "directions": 2,
                    "position": _world_position(axis, beam_lo, anchor, joint_offset),
                    "rotation": _splice_connector_rotation(axis),
                }
            )
            pos_units += 1

    return instances, split_info


def _rollup_parts(instances: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    connector_3d3w = 0
    connector_1d2w = 0
    support_by_units: Counter[int] = Counter()
    lockpin_units = 0

    for inst in instances:
        if inst["type"] == "connector":
            if inst["dimensions"] == 3:
                connector_3d3w += 1
            elif inst["dimensions"] == 1 and inst["directions"] == 2:
                connector_1d2w += 1
        elif inst["type"] == "support":
            units = inst["units"]
            support_by_units[units] += 1
            lockpin_units += units

    parts: list[dict[str, Any]] = []
    if connector_3d3w:
        parts.append(
            {
                "type": "connector",
                "sku": "HR-CONNECTOR-3D3W",
                "dimensions": 3,
                "directions": 3,
                "quantity": connector_3d3w,
            }
        )
    if connector_1d2w:
        parts.append(
            {
                "type": "connector",
                "sku": "HR-CONNECTOR-1D2W",
                "dimensions": 1,
                "directions": 2,
                "quantity": connector_1d2w,
            }
        )
    for units in sorted(support_by_units):
        parts.append(
            {
                "type": "support",
                "sku": f"HR-SUPPORT-{units}U",
                "units": units,
                "quantity": support_by_units[units],
            }
        )
    parts.append(
        {
            "type": "lockpin",
            "sku": "HR-LOCKPIN-STANDARD",
            "quantity": lockpin_units,
        }
    )
    return parts, lockpin_units


def build_box_frame(dimensions: Dimensions) -> dict[str, Any]:
    """Build a rectangular prism frame W x D x H in HR units."""
    dimensions.validate()
    w, d, h = dimensions.width, dimensions.depth, dimensions.height
    u = BASE_UNIT_MM

    w_beam = face_edge_beam_units(w)
    d_beam = face_edge_beam_units(d)
    v_beam = face_edge_beam_units(h)

    instances: list[dict[str, Any]] = []
    splits: dict[str, Any] = {}

    for x, y, tag in _corner_xy(w, d):
        instances.append(
            {
                "id": f"connector_bottom_{tag}",
                "type": "connector",
                "dimensions": 3,
                "directions": 3,
                "position": [x, y, u / 2],
                "rotation": _connector_rotation(tag, "bottom"),
            }
        )
        instances.append(
            {
                "id": f"connector_top_{tag}",
                "type": "connector",
                "dimensions": 3,
                "directions": 3,
                "position": [x, y, h * u - u / 2],
                "rotation": _connector_rotation(tag, "top"),
            }
        )
        run_instances, split_info = _emit_support_run(
            f"support_vertical_{tag}",
            v_beam,
            (x, y, h * u / 2),
            _ROTATION_VERTICAL_BEAM,
            "z",
            w,
            d,
            h,
        )
        instances.extend(run_instances)
        splits[f"support_vertical_{tag}"] = split_info

    edge_runs = [
        ("support_bottom_front", w_beam, (w * u / 2, u / 2, u / 2), _ROTATION_WIDTH_BEAM, "x"),
        ("support_bottom_back", w_beam, (w * u / 2, d * u - u / 2, u / 2), _ROTATION_WIDTH_BEAM, "x"),
        ("support_bottom_left", d_beam, (u / 2, d * u / 2, u / 2), _ROTATION_DEPTH_BEAM, "y"),
        ("support_bottom_right", d_beam, (w * u - u / 2, d * u / 2, u / 2), _ROTATION_DEPTH_BEAM, "y"),
        ("support_top_front", w_beam, (w * u / 2, u / 2, h * u - u / 2), _ROTATION_WIDTH_BEAM, "x"),
        ("support_top_back", w_beam, (w * u / 2, d * u - u / 2, h * u - u / 2), _ROTATION_WIDTH_BEAM, "x"),
        ("support_top_left", d_beam, (u / 2, d * u / 2, h * u - u / 2), _ROTATION_DEPTH_BEAM, "y"),
        ("support_top_right", d_beam, (w * u - u / 2, d * u / 2, h * u - u / 2), _ROTATION_DEPTH_BEAM, "y"),
    ]
    for prefix, total, anchor, rot, axis in edge_runs:
        run_instances, split_info = _emit_support_run(
            prefix, total, anchor, rot, axis, w, d, h
        )
        instances.extend(run_instances)
        splits[prefix] = split_info

    parts, lockpin_units = _rollup_parts(instances)

    return {
        "dimensions": {"width": w, "depth": d, "height": h},
        "dimensions_mm": {
            "width": dimensions.width_mm,
            "depth": dimensions.depth_mm,
            "height": dimensions.height_mm,
        },
        "face_topology": {
            "front": build_face_topology(w, h),
            "back": build_face_topology(w, h),
            "left": build_face_topology(d, h),
            "right": build_face_topology(d, h),
        },
        "splits": splits,
        "parts": parts,
        "instances": instances,
        "lockpin_total": lockpin_units,
    }
