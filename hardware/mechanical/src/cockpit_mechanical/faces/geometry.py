"""Face geometry helpers."""

from __future__ import annotations

from cockpit_mechanical.faces.constants import (
    CONNECTOR_OUTER_MM,
    FACE_DEPTH_MM,
    FACE_SPANS,
    FaceName,
    ThinAxis,
)
from cockpit_mechanical.frame import BASE_UNIT_MM, Dimensions


def _mm(value: float) -> float:
    return round(value, 3)


def lockpin_hole_count(span_u: int, span_v: int) -> int:
    count = 0
    if span_u > 2:
        count += 2 * (span_u - 2)
    if span_v > 2:
        count += 2 * (span_v - 2)
    return count


def _exterior_center(connector_center: float, exterior_sign: int) -> float:
    half_connector = CONNECTOR_OUTER_MM / 2
    half_depth = FACE_DEPTH_MM / 2
    if exterior_sign < 0:
        return _mm(connector_center - half_connector + half_depth)
    return _mm(connector_center + half_connector - half_depth)


def face_geometry(face: FaceName, dimensions: Dimensions) -> tuple[list[float], list[float]]:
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


def face_blank_size_mm(
    face: FaceName,
    span_u: int,
    full_span_v: int,
) -> tuple[list[float], ThinAxis]:
    u = BASE_UNIT_MM
    if face in ("front", "back"):
        return [_mm(span_u * u), FACE_DEPTH_MM, _mm(full_span_v * u)], "y"
    if face in ("left", "right"):
        return [FACE_DEPTH_MM, _mm(span_u * u), _mm(full_span_v * u)], "x"
    if face in ("top", "bottom"):
        return [_mm(span_u * u), _mm(full_span_v * u), FACE_DEPTH_MM], "z"
    raise ValueError(f"Unknown face: {face}")


def face_segment_sku(panel: str, span_u: int, seg_span_v: int, v_offset_units: int) -> str:
    label = "BLANK" if panel == "blank" else panel
    return f"HR-FACE-{label}-{span_u}x{seg_span_v}@{v_offset_units}"
