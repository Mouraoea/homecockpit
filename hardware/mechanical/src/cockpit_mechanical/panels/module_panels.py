"""Build module panel instances and printable parts from YAML config."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cockpit_mechanical.panels.constants import CORNER_CUTOUT, PANEL_DEPTH_MM, SIDE_SPANS, SideName, ThinAxis
from cockpit_mechanical.panels.cutouts import resolve_component_holes
from cockpit_mechanical.panels.geometry import (
    panel_blank_size_mm,
    side_panel_geometry,
    panel_segment_sku,
    lockpin_hole_count,
)
from cockpit_mechanical.panels.panel_dsl import resolve_panel_stack
from cockpit_mechanical.frame import BASE_UNIT_MM, Dimensions
from cockpit_mechanical.yaml_registry import load_panel_definition


def _segment_instance_and_part(
    *,
    side_name: SideName,
    panel: str,
    span_u: int,
    full_span_v: int,
    seg_span_v: int,
    v_offset_units: int,
    size_mm: list[float],
    center: list[float],
    thin_axis: ThinAxis,
    instance_index: int,
    component_holes: list[dict[str, Any]] | None = None,
    part_rollups: dict[tuple[SideName, str, int, int, int, int, ThinAxis], dict[str, Any]],
) -> dict[str, Any]:
    holes = component_holes or []
    instance = {
        "id": f"panel_{side_name}_{panel}_{instance_index}",
        "type": "panel",
        "side": side_name,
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
    if holes:
        instance["component_holes"] = holes

    key = (side_name, panel, span_u, seg_span_v, v_offset_units, full_span_v, thin_axis)
    if key not in part_rollups:
        part_rollups[key] = {
            "type": "panel",
            "sku": panel_segment_sku(panel, span_u, seg_span_v, v_offset_units),
            "side": side_name,
            "panel": panel,
            "span_width_units": span_u,
            "span_height_units": full_span_v,
            "seg_span_v_units": seg_span_v,
            "full_span_v_units": full_span_v,
            "v_offset_units": v_offset_units,
            "clip_segment": True,
            "size_mm": size_mm,
            "depth_mm": PANEL_DEPTH_MM,
            "thin_axis": thin_axis,
            "corner_cutout": CORNER_CUTOUT,
            "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
            "quantity": 0,
        }
        if holes:
            part_rollups[key]["component_holes"] = holes
    part_rollups[key]["quantity"] += 1
    return instance


def build_panels(
    panels_config: dict[str, Any],
    dimensions: Dimensions,
    panels_dir: Path | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    instances: list[dict[str, Any]] = []
    part_rollups: dict[tuple[SideName, str, int, int, int, int, ThinAxis], dict[str, Any]] = {}
    panel_rollups: dict[tuple[str, int, int], dict[str, Any]] = {}

    for side_name, span_keys in SIDE_SPANS.items():
        config = panels_config.get(side_name) or {}
        panel = config.get("panel", "none")
        if panel == "none":
            continue

        span_w_key, span_h_key = span_keys
        span_u = int(getattr(dimensions, span_w_key))
        full_span_v = int(getattr(dimensions, span_h_key))
        size_mm, center = side_panel_geometry(side_name, dimensions)
        _, thin_axis = panel_blank_size_mm(side_name, span_u, full_span_v)

        if isinstance(panel, list):
            if panels_dir is None:
                raise ValueError(
                    f"Side '{side_name}' uses a panel list but no panels_dir was provided"
                )
            segments = resolve_panel_stack(
                panel,
                side=side_name,
                span_u=span_u,
                full_span_v=full_span_v,
                panels_dir=panels_dir,
            )
            for index, seg in enumerate(segments):
                component_holes: list[dict[str, Any]] = []
                if seg["panel"] != "blank":
                    panel_def = load_panel_definition(seg["panel"], panels_dir)
                    width_mm = span_u * BASE_UNIT_MM
                    height_mm = seg["seg_span_v"] * BASE_UNIT_MM
                    component_holes = resolve_component_holes(
                        panel_def,
                        side=side_name,
                        width_mm=width_mm,
                        height_mm=height_mm,
                        thin_axis=thin_axis,
                    )
                instances.append(
                    _segment_instance_and_part(
                        side_name=side_name,
                        panel=seg["panel"],
                        span_u=span_u,
                        full_span_v=full_span_v,
                        seg_span_v=seg["seg_span_v"],
                        v_offset_units=seg["v_offset_units"],
                        size_mm=size_mm,
                        center=center,
                        thin_axis=thin_axis,
                        instance_index=index,
                        component_holes=component_holes,
                        part_rollups=part_rollups,
                    )
                )
            continue

        if panel != "blank":
            raise ValueError(
                f"Unsupported panel type '{panel}' on side '{side_name}' "
                f"(supported: none, blank, or a list of panel ids)"
            )

        instances.append(
            {
                "id": f"panel_{side_name}",
                "type": "panel",
                "side": side_name,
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
                "type": "panel",
                "sku": f"HR-PANEL-BLANK-{span_u}x{full_span_v}",
                "panel": panel,
                "span_width_units": span_u,
                "span_height_units": full_span_v,
                "size_mm": size_mm,
                "depth_mm": PANEL_DEPTH_MM,
                "corner_cutout": CORNER_CUTOUT,
                "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
                "quantity": 0,
            }
        panel_rollups[key]["quantity"] += 1

    parts = [part_rollups[key] for key in sorted(part_rollups)]
    parts.extend(panel_rollups[key] for key in sorted(panel_rollups))
    return instances, parts
