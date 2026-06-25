"""Standalone panel segment spec building."""

from __future__ import annotations

from typing import Any

from cockpit_mechanical.panels.constants import (
    CORNER_CUTOUT,
    MIN_SIDE_SPAN_UNITS,
    PANEL_DEPTH_MM,
    SIDE_SPANS,
)
from cockpit_mechanical.panels.geometry import panel_blank_size_mm, panel_segment_sku


def validate_panel_segment(
    *,
    side: str,
    span_u: int,
    full_span_v: int,
    seg_span_v: int,
    v_offset_units: int,
    panel: str,
) -> None:
    if side not in SIDE_SPANS:
        raise ValueError(
            f"Unknown side '{side}' (supported: {', '.join(SIDE_SPANS)})"
        )
    if span_u < MIN_SIDE_SPAN_UNITS:
        raise ValueError(f"span_u must be >= {MIN_SIDE_SPAN_UNITS}, got {span_u}")
    if full_span_v < MIN_SIDE_SPAN_UNITS:
        raise ValueError(f"full_span_v must be >= {MIN_SIDE_SPAN_UNITS}, got {full_span_v}")
    if seg_span_v <= 0:
        raise ValueError(f"segment.span_v must be > 0, got {seg_span_v}")
    if v_offset_units < 0:
        raise ValueError(f"segment.v_offset must be >= 0, got {v_offset_units}")
    if v_offset_units + seg_span_v > full_span_v:
        raise ValueError(
            f"segment exceeds side: v_offset ({v_offset_units}) + span_v ({seg_span_v}) "
            f"> full_span_v ({full_span_v})"
        )


def build_panel_segment(definition: dict[str, Any]) -> dict[str, Any]:
    if "height" in definition and "side" not in definition:
        raise ValueError(
            f"Panel '{definition.get('id')}' defines only height; "
            "use it from a module side panel list or add side/span fields for standalone build"
        )

    side = str(definition["side"])
    span_u = int(definition["span_u"])
    full_span_v = int(definition["full_span_v"])
    segment = definition.get("segment") or {}
    seg_span_v = int(segment["span_v"])
    v_offset_units = int(segment["v_offset"])
    panel = definition.get("panel", "blank")

    validate_panel_segment(
        side=side,
        span_u=span_u,
        full_span_v=full_span_v,
        seg_span_v=seg_span_v,
        v_offset_units=v_offset_units,
        panel=panel,
    )

    size_mm, thin_axis = panel_blank_size_mm(side, span_u, full_span_v)
    panel_id = definition["id"]

    return {
        "schema_version": "1",
        "id": panel_id,
        "description": definition.get("description", ""),
        "side": side,
        "panel": panel,
        "span_u": span_u,
        "full_span_v": full_span_v,
        "seg_span_v": seg_span_v,
        "v_offset_units": v_offset_units,
        "size_mm": size_mm,
        "thin_axis": thin_axis,
        "depth_mm": PANEL_DEPTH_MM,
        "corner_cutout": CORNER_CUTOUT,
        "sku": panel_segment_sku(panel, span_u, seg_span_v, v_offset_units),
    }
