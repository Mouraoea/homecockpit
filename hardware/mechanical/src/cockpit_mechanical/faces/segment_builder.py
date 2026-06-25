"""Standalone face segment spec building."""

from __future__ import annotations

from typing import Any

from cockpit_mechanical.faces.constants import (
    CORNER_CUTOUT,
    FACE_DEPTH_MM,
    FACE_SPANS,
    MIN_FACE_SPAN_UNITS,
    FaceName,
)
from cockpit_mechanical.faces.geometry import face_blank_size_mm, face_segment_sku


def validate_face_segment(
    *,
    face: str,
    span_u: int,
    full_span_v: int,
    seg_span_v: int,
    v_offset_units: int,
    panel: str,
) -> None:
    if face not in FACE_SPANS:
        raise ValueError(
            f"Unknown face '{face}' (supported: {', '.join(FACE_SPANS)})"
        )
    if span_u < MIN_FACE_SPAN_UNITS:
        raise ValueError(f"span_u must be >= {MIN_FACE_SPAN_UNITS}, got {span_u}")
    if full_span_v < MIN_FACE_SPAN_UNITS:
        raise ValueError(f"full_span_v must be >= {MIN_FACE_SPAN_UNITS}, got {full_span_v}")
    if seg_span_v <= 0:
        raise ValueError(f"segment.span_v must be > 0, got {seg_span_v}")
    if v_offset_units < 0:
        raise ValueError(f"segment.v_offset must be >= 0, got {v_offset_units}")
    if v_offset_units + seg_span_v > full_span_v:
        raise ValueError(
            f"segment exceeds face: v_offset ({v_offset_units}) + span_v ({seg_span_v}) "
            f"> full_span_v ({full_span_v})"
        )


def build_face_segment(definition: dict[str, Any]) -> dict[str, Any]:
    if "height" in definition and "face" not in definition:
        raise ValueError(
            f"Panel '{definition.get('id')}' defines only height; "
            "use it from a module face panel list or add face/span fields for standalone build"
        )

    face = str(definition["face"])
    span_u = int(definition["span_u"])
    full_span_v = int(definition["full_span_v"])
    segment = definition.get("segment") or {}
    seg_span_v = int(segment["span_v"])
    v_offset_units = int(segment["v_offset"])
    panel = definition.get("panel", "blank")

    validate_face_segment(
        face=face,
        span_u=span_u,
        full_span_v=full_span_v,
        seg_span_v=seg_span_v,
        v_offset_units=v_offset_units,
        panel=panel,
    )

    size_mm, thin_axis = face_blank_size_mm(face, span_u, full_span_v)
    face_id = definition["id"]

    return {
        "schema_version": "1",
        "id": face_id,
        "description": definition.get("description", ""),
        "face": face,
        "panel": panel,
        "span_u": span_u,
        "full_span_v": full_span_v,
        "seg_span_v": seg_span_v,
        "v_offset_units": v_offset_units,
        "size_mm": size_mm,
        "thin_axis": thin_axis,
        "depth_mm": FACE_DEPTH_MM,
        "corner_cutout": CORNER_CUTOUT,
        "sku": face_segment_sku(panel, span_u, seg_span_v, v_offset_units),
    }
