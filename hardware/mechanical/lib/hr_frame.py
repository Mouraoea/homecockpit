"""HomeRacker rectangular frame topology (C-B-C / connector-beam-connector)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any

BASE_UNIT_MM = 15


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
# Keys: corner tag (fl/fr/bl/br), layer (bottom/top).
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

# Default support() length axis is +Y. Rotations to align beams with frame edges.
_ROTATION_WIDTH_BEAM = [0, 0, 90]   # front/back spans along X
_ROTATION_DEPTH_BEAM = [0, 0, 0]    # left/right spans along Y
_ROTATION_VERTICAL_BEAM = [90, 0, 0]


def _connector_rotation(corner: str, layer: str) -> list[int]:
    key = (corner, layer)
    if key not in _CONNECTOR_ROTATIONS:
        raise KeyError(f"No connector rotation for corner={corner} layer={layer}")
    return list(_CONNECTOR_ROTATIONS[key])


def build_box_frame(dimensions: Dimensions) -> dict[str, Any]:
    """Build a rectangular prism frame W x D x H in HR units."""
    dimensions.validate()
    w, d, h = dimensions.width, dimensions.depth, dimensions.height
    u = BASE_UNIT_MM

    w_beam = face_edge_beam_units(w)
    d_beam = face_edge_beam_units(d)
    v_beam = face_edge_beam_units(h)

    instances: list[dict[str, Any]] = []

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
        instances.append(
            {
                "id": f"support_vertical_{tag}",
                "type": "support",
                "units": v_beam,
                "position": [x, y, h * u / 2],
                "rotation": list(_ROTATION_VERTICAL_BEAM),
            }
        )

    instances.extend(
        [
            {
                "id": "support_bottom_front",
                "type": "support",
                "units": w_beam,
                "position": [w * u / 2, u / 2, u / 2],
                "rotation": list(_ROTATION_WIDTH_BEAM),
            },
            {
                "id": "support_bottom_back",
                "type": "support",
                "units": w_beam,
                "position": [w * u / 2, d * u - u / 2, u / 2],
                "rotation": list(_ROTATION_WIDTH_BEAM),
            },
            {
                "id": "support_bottom_left",
                "type": "support",
                "units": d_beam,
                "position": [u / 2, d * u / 2, u / 2],
                "rotation": list(_ROTATION_DEPTH_BEAM),
            },
            {
                "id": "support_bottom_right",
                "type": "support",
                "units": d_beam,
                "position": [w * u - u / 2, d * u / 2, u / 2],
                "rotation": list(_ROTATION_DEPTH_BEAM),
            },
            {
                "id": "support_top_front",
                "type": "support",
                "units": w_beam,
                "position": [w * u / 2, u / 2, h * u - u / 2],
                "rotation": list(_ROTATION_WIDTH_BEAM),
            },
            {
                "id": "support_top_back",
                "type": "support",
                "units": w_beam,
                "position": [w * u / 2, d * u - u / 2, h * u - u / 2],
                "rotation": list(_ROTATION_WIDTH_BEAM),
            },
            {
                "id": "support_top_left",
                "type": "support",
                "units": d_beam,
                "position": [u / 2, d * u / 2, h * u - u / 2],
                "rotation": list(_ROTATION_DEPTH_BEAM),
            },
            {
                "id": "support_top_right",
                "type": "support",
                "units": d_beam,
                "position": [w * u - u / 2, d * u / 2, h * u - u / 2],
                "rotation": list(_ROTATION_DEPTH_BEAM),
            },
        ]
    )

    part_counts: Counter[str] = Counter()
    connector_qty = 0
    support_by_units: Counter[int] = Counter()
    lockpin_units = 0

    for inst in instances:
        if inst["type"] == "connector":
            connector_qty += 1
            part_counts["HR-CONNECTOR-3D3W"] += 1
        elif inst["type"] == "support":
            units = inst["units"]
            support_by_units[units] += 1
            lockpin_units += units

    parts: list[dict[str, Any]] = [
        {
            "type": "connector",
            "sku": "HR-CONNECTOR-3D3W",
            "dimensions": 3,
            "directions": 3,
            "quantity": connector_qty,
        }
    ]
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
        "parts": parts,
        "instances": instances,
        "lockpin_total": lockpin_units,
    }
