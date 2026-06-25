"""Build module face instances and printable parts from YAML config."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cockpit_mechanical.faces.constants import CORNER_CUTOUT, FACE_DEPTH_MM, FACE_SPANS, FaceName, ThinAxis
from cockpit_mechanical.faces.geometry import (
    face_blank_size_mm,
    face_geometry,
    face_segment_sku,
    lockpin_hole_count,
)
from cockpit_mechanical.faces.panel_dsl import resolve_panel_stack
from cockpit_mechanical.frame import Dimensions


def _segment_instance_and_part(
    *,
    face_name: FaceName,
    panel: str,
    span_u: int,
    full_span_v: int,
    seg_span_v: int,
    v_offset_units: int,
    size_mm: list[float],
    center: list[float],
    thin_axis: ThinAxis,
    instance_index: int,
    part_rollups: dict[tuple[str, int, int, int], dict[str, Any]],
) -> dict[str, Any]:
    instance = {
        "id": f"face_{face_name}_{panel}_{instance_index}",
        "type": "face",
        "face": face_name,
        "panel": panel,
        "span_units": [span_u, full_span_v],
        "seg_span_v_units": seg_span_v,
        "full_span_v_units": full_span_v,
        "v_offset_units": v_offset_units,
        "clip_segment": True,
        "size_mm": size_mm,
        "thin_axis": thin_axis,
        "position": center,
        "rotation": [0, 0, 0],
        "corner_cutout": CORNER_CUTOUT,
        "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
    }

    key = (panel, span_u, seg_span_v, v_offset_units)
    if key not in part_rollups:
        part_rollups[key] = {
            "type": "face",
            "sku": face_segment_sku(panel, span_u, seg_span_v, v_offset_units),
            "panel": panel,
            "span_width_units": span_u,
            "span_height_units": full_span_v,
            "seg_span_v_units": seg_span_v,
            "full_span_v_units": full_span_v,
            "v_offset_units": v_offset_units,
            "clip_segment": True,
            "size_mm": size_mm,
            "depth_mm": FACE_DEPTH_MM,
            "thin_axis": thin_axis,
            "corner_cutout": CORNER_CUTOUT,
            "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
            "quantity": 0,
        }
    part_rollups[key]["quantity"] += 1
    return instance


def build_faces(
    faces_config: dict[str, Any],
    dimensions: Dimensions,
    faces_dir: Path | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    instances: list[dict[str, Any]] = []
    part_rollups: dict[tuple[str, int, int, int], dict[str, Any]] = {}
    panel_rollups: dict[tuple[str, int, int], dict[str, Any]] = {}

    for face_name, span_keys in FACE_SPANS.items():
        config = faces_config.get(face_name) or {}
        panel = config.get("panel", "none")
        if panel == "none":
            continue

        span_w_key, span_h_key = span_keys
        span_u = int(getattr(dimensions, span_w_key))
        full_span_v = int(getattr(dimensions, span_h_key))
        size_mm, center = face_geometry(face_name, dimensions)
        _, thin_axis = face_blank_size_mm(face_name, span_u, full_span_v)

        if isinstance(panel, list):
            if faces_dir is None:
                raise ValueError(
                    f"Face '{face_name}' uses a panel list but no faces_dir was provided"
                )
            segments = resolve_panel_stack(
                panel,
                face=face_name,
                span_u=span_u,
                full_span_v=full_span_v,
                faces_dir=faces_dir,
            )
            for index, seg in enumerate(segments):
                instances.append(
                    _segment_instance_and_part(
                        face_name=face_name,
                        panel=seg["panel"],
                        span_u=span_u,
                        full_span_v=full_span_v,
                        seg_span_v=seg["seg_span_v"],
                        v_offset_units=seg["v_offset_units"],
                        size_mm=size_mm,
                        center=center,
                        thin_axis=thin_axis,
                        instance_index=index,
                        part_rollups=part_rollups,
                    )
                )
            continue

        if panel != "blank":
            raise ValueError(
                f"Unsupported panel type '{panel}' on face '{face_name}' "
                f"(supported: none, blank, or a list of panel ids)"
            )

        instances.append(
            {
                "id": f"face_{face_name}",
                "type": "face",
                "face": face_name,
                "panel": "blank",
                "span_units": [span_u, full_span_v],
                "size_mm": size_mm,
                "position": center,
                "rotation": [0, 0, 0],
                "corner_cutout": CORNER_CUTOUT,
                "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
            }
        )
        key = (panel, span_u, full_span_v)
        if key not in panel_rollups:
            panel_rollups[key] = {
                "type": "face",
                "sku": f"HR-FACE-BLANK-{span_u}x{full_span_v}",
                "panel": panel,
                "span_width_units": span_u,
                "span_height_units": full_span_v,
                "size_mm": size_mm,
                "depth_mm": FACE_DEPTH_MM,
                "corner_cutout": CORNER_CUTOUT,
                "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
                "quantity": 0,
            }
        panel_rollups[key]["quantity"] += 1

    parts = [part_rollups[key] for key in sorted(part_rollups)]
    parts.extend(panel_rollups[key] for key in sorted(panel_rollups))
    return instances, parts
