"""HomeRacker module face panels (blank covers flush with connector outers)."""

from __future__ import annotations

from typing import Any, Literal

from hr_frame import BASE_UNIT_MM, Dimensions

# 3D3W connector outer span minus 15 mm support beam, halved per side.
CONNECTOR_OUTER_MM = 19.2
FACE_DEPTH_MM = round((CONNECTOR_OUTER_MM - BASE_UNIT_MM) / 2, 3)
# L-shaped corner cutout clearing 3D3W connectors (from each corner, along edge then inward).
CORNER_CUT_SIDE_MM = 30.1
CORNER_CUT_WIDTH_MM = 17.2

CORNER_CUTOUT = {
    "side_mm": CORNER_CUT_SIDE_MM,
    "width_mm": CORNER_CUT_WIDTH_MM,
}


def _mm(value: float) -> float:
    return round(value, 3)


def lockpin_hole_count(span_u: int, span_v: int) -> int:
    """Lockpin holes along the four interior frame edges (matches face_blank.scad)."""
    count = 0
    if span_u > 2:
        count += 2 * (span_u - 2)
    if span_v > 2:
        count += 2 * (span_v - 2)
    return count


def _exterior_center(connector_center: float, exterior_sign: int) -> float:
    """Center on one axis so the panel outer face is flush with the connector outer face."""
    half_connector = CONNECTOR_OUTER_MM / 2
    half_depth = FACE_DEPTH_MM / 2
    if exterior_sign < 0:
        return _mm(connector_center - half_connector + half_depth)
    return _mm(connector_center + half_connector - half_depth)

FaceName = Literal["front", "back", "left", "right", "top", "bottom"]

# Span along the two in-plane axes for each face (HR units).
_FACE_SPANS: dict[FaceName, tuple[str, str]] = {
    "front": ("width", "height"),
    "back": ("width", "height"),
    "left": ("depth", "height"),
    "right": ("depth", "height"),
    "top": ("width", "depth"),
    "bottom": ("width", "depth"),
}


def _face_geometry(face: FaceName, dimensions: Dimensions) -> tuple[list[float], list[float]]:
    """Return (size_mm [x,y,z], center_position) for a full blank face."""
    u = BASE_UNIT_MM
    w, d, h = dimensions.width, dimensions.depth, dimensions.height

    if face == "front":
        return [_mm(w * u), FACE_DEPTH_MM, _mm(h * u)], [
            _mm(w * u / 2),
            _exterior_center(u / 2, -1),
            _mm(h * u / 2),
        ]
    if face == "back":
        return [_mm(w * u), FACE_DEPTH_MM, _mm(h * u)], [
            _mm(w * u / 2),
            _exterior_center(d * u - u / 2, 1),
            _mm(h * u / 2),
        ]
    if face == "left":
        return [FACE_DEPTH_MM, _mm(d * u), _mm(h * u)], [
            _exterior_center(u / 2, -1),
            _mm(d * u / 2),
            _mm(h * u / 2),
        ]
    if face == "right":
        return [FACE_DEPTH_MM, _mm(d * u), _mm(h * u)], [
            _exterior_center(w * u - u / 2, 1),
            _mm(d * u / 2),
            _mm(h * u / 2),
        ]
    if face == "bottom":
        return [_mm(w * u), _mm(d * u), FACE_DEPTH_MM], [
            _mm(w * u / 2),
            _mm(d * u / 2),
            _exterior_center(u / 2, -1),
        ]
    if face == "top":
        return [_mm(w * u), _mm(d * u), FACE_DEPTH_MM], [
            _mm(w * u / 2),
            _mm(d * u / 2),
            _exterior_center(h * u - u / 2, 1),
        ]
    raise ValueError(f"Unknown face: {face}")


def build_faces(
    faces_config: dict[str, Any],
    dimensions: Dimensions,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build positioned face instances and printable part entries from module YAML."""
    instances: list[dict[str, Any]] = []
    part_rollups: dict[tuple[str, int, int], dict[str, Any]] = {}

    for face_name, span_keys in _FACE_SPANS.items():
        config = faces_config.get(face_name) or {}
        panel = config.get("panel", "none")
        if panel == "none":
            continue
        if panel != "blank":
            raise ValueError(
                f"Unsupported panel type '{panel}' on face '{face_name}' (supported: none, blank)"
            )

        span_w_key, span_h_key = span_keys
        span_w = int(getattr(dimensions, span_w_key))
        span_h = int(getattr(dimensions, span_h_key))
        size_mm, center = _face_geometry(face_name, dimensions)

        instances.append(
            {
                "id": f"face_{face_name}",
                "type": "face",
                "face": face_name,
                "panel": "blank",
                "span_units": [span_w, span_h],
                "size_mm": size_mm,
                "position": center,
                "rotation": [0, 0, 0],
                "corner_cutout": CORNER_CUTOUT,
                "lockpin_holes": lockpin_hole_count(span_w, span_h),
            }
        )
        key = (panel, span_w, span_h)
        if key not in part_rollups:
            part_rollups[key] = {
                "type": "face",
                "sku": f"HR-FACE-BLANK-{span_w}x{span_h}",
                "panel": panel,
                "span_width_units": span_w,
                "span_height_units": span_h,
                "size_mm": size_mm,
                "depth_mm": FACE_DEPTH_MM,
                "corner_cutout": CORNER_CUTOUT,
                "lockpin_holes": lockpin_hole_count(span_w, span_h),
                "quantity": 0,
            }
        part_rollups[key]["quantity"] += 1

    parts = [part_rollups[key] for key in sorted(part_rollups)]

    return instances, parts
