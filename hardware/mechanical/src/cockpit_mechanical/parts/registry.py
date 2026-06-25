"""Unified part-type registry for SCAD emit, STL render, and BOM."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cockpit_mechanical.panels.constants import CORNER_CUT_SIDE_MM, CORNER_CUT_WIDTH_MM
from cockpit_mechanical.panels.cutouts import (
    cutout_openscad_literals,
    holes_for_full_blank_render,
)
from cockpit_mechanical.parts.context import PartContext

EmitBodyFn = Callable[[dict[str, Any], PartContext], str]
ResolveIncludeFn = Callable[[PartContext], Path]
BuildStlDefinesFn = Callable[[dict[str, Any], PartContext], dict[str, str | int | float | bool]]
ScadPathFn = Callable[[dict[str, Any], PartContext], Path]
BomExtrasFn = Callable[[dict[str, Any]], dict[str, Any]]


def panel_corner_values(
    part: dict[str, Any],
    defaults: dict[str, Any],
) -> tuple[float, float]:
    cut = part.get("corner_cutout", defaults)
    side = cut.get("side_mm", defaults.get("side_mm", CORNER_CUT_SIDE_MM))
    width = cut.get("width_mm", defaults.get("width_mm", CORNER_CUT_WIDTH_MM))
    return float(side), float(width)


def _panel_cutout_literals(panel: dict[str, Any]) -> tuple[str, str]:
    cutouts = panel.get("component_holes") or []
    if panel.get("clip_segment"):
        cutouts = holes_for_full_blank_render(
            cutouts,
            clip_segment=True,
            v_offset_units=int(panel["v_offset_units"]),
            seg_span_v_units=int(panel["seg_span_v_units"]),
            full_span_v_units=int(panel.get("full_span_v_units", panel.get("span_height_units", 0))),
        )
    return cutout_openscad_literals(cutouts)


def panel_scad_body(inst: dict[str, Any], ctx: PartContext) -> str:
    sx, sy, sz = inst["size_mm"]
    defaults = ctx.panel_corner_cutout_defaults()
    side, width = panel_corner_values(inst, defaults)
    span_u, span_v = inst["span_units"]
    holes, rect_holes = _panel_cutout_literals(inst)

    if inst.get("clip_segment"):
        full_span_v = inst.get("full_span_v_units", span_v)
        seg_span_v = inst["seg_span_v_units"]
        v_offset = inst["v_offset_units"]
        thin_axis = inst.get("thin_axis", "z")
        return (
            f"panel_segment(size_x={sx}, size_y={sy}, size_z={sz}, "
            f"span_u={span_u}, full_span_v={full_span_v}, "
            f"seg_span_v={seg_span_v}, v_offset_units={v_offset}, "
            f"cut_side={side}, cut_width={width}, "
            f'thin_axis="{thin_axis}", holes={holes}, rect_holes={rect_holes});'
        )

    return (
        f"panel_blank(size_x={sx}, size_y={sy}, size_z={sz}, "
        f"span_u={span_u}, span_v={span_v}, "
        f"cut_side={side}, cut_width={width}, holes={holes}, rect_holes={rect_holes});"
    )


def panel_stl_defines(part: dict[str, Any], ctx: PartContext) -> dict[str, str | int | float | bool]:
    sx, sy, sz = part["size_mm"]
    defaults = ctx.panel_corner_cutout_defaults()
    side, width = panel_corner_values(part, defaults)
    holes, rect_holes = _panel_cutout_literals(part)

    if part.get("clip_segment"):
        return {
            "size_x": sx,
            "size_y": sy,
            "size_z": sz,
            "span_u": part["span_width_units"],
            "full_span_v": part["full_span_v_units"],
            "seg_span_v": part["seg_span_v_units"],
            "v_offset_units": part["v_offset_units"],
            "cut_side": side,
            "cut_width": width,
            "thin_axis": f'"{part["thin_axis"]}"',
            "holes": holes,
            "rect_holes": rect_holes,
        }

    return {
        "size_x": sx,
        "size_y": sy,
        "size_z": sz,
        "span_u": part["span_width_units"],
        "span_v": part["span_height_units"],
        "cut_side": side,
        "cut_width": width,
        "holes": holes,
        "rect_holes": rect_holes,
    }


@dataclass(frozen=True)
class PartTypeHandler:
    type_name: str
    emit_instance_body: EmitBodyFn
    resolve_use_include: ResolveIncludeFn | None = None
    build_stl_defines: BuildStlDefinesFn | None = None
    scad_path: ScadPathFn | None = None
    bom_entry_extras: BomExtrasFn | None = None
    renders_stl: bool = True


def _homeracker_core_main(ctx: PartContext) -> Path:
    return ctx.mechanical_root / "vendor" / "homeracker" / "models" / "core" / "main.scad"


def _connector_emit(inst: dict[str, Any], _ctx: PartContext) -> str:
    return f'connector({inst["dimensions"]}, {inst["directions"]}, "none", false);'


def _support_emit(inst: dict[str, Any], _ctx: PartContext) -> str:
    return f"support(units={inst['units']});"


def _connector_stl(part: dict[str, Any], ctx: PartContext) -> dict[str, str | int | float | bool]:
    return {
        "dimensions": part["dimensions"],
        "directions": part["directions"],
        "optimal_orientation": True,
    }


def _support_stl(part: dict[str, Any], _ctx: PartContext) -> dict[str, str | int | float | bool]:
    return {"units": part["units"]}


def _connector_scad(part: dict[str, Any], ctx: PartContext) -> Path:
    del part
    return ctx.homeracker_core_parts() / "connector.scad"


def _support_scad(part: dict[str, Any], ctx: PartContext) -> Path:
    del part
    return ctx.homeracker_core_parts() / "support.scad"


def _lockpin_scad(part: dict[str, Any], ctx: PartContext) -> Path:
    del part
    return ctx.homeracker_core_parts() / "lockpin.scad"


def _panel_scad(part: dict[str, Any], ctx: PartContext) -> Path:
    if part.get("clip_segment"):
        return ctx.panel_segment_scad()
    return ctx.panel_blank_scad()


def _panel_include(ctx: PartContext) -> Path:
    return ctx.panel_blank_scad()


PART_HANDLERS: dict[str, PartTypeHandler] = {
    "connector": PartTypeHandler(
        type_name="connector",
        emit_instance_body=_connector_emit,
        resolve_use_include=lambda ctx: _homeracker_core_main(ctx),
        build_stl_defines=_connector_stl,
        scad_path=_connector_scad,
        bom_entry_extras=lambda _part: {"notes": "Print with optimal_orientation=true"},
    ),
    "support": PartTypeHandler(
        type_name="support",
        emit_instance_body=_support_emit,
        resolve_use_include=lambda ctx: _homeracker_core_main(ctx),
        build_stl_defines=_support_stl,
        scad_path=_support_scad,
    ),
    "lockpin": PartTypeHandler(
        type_name="lockpin",
        emit_instance_body=lambda _inst, _ctx: "",
        build_stl_defines=None,
        scad_path=_lockpin_scad,
        bom_entry_extras=lambda _part: {
            "notes": "Print multiple; consider MakerWorld 100-pin plate"
        },
        renders_stl=True,
    ),
    "panel": PartTypeHandler(
        type_name="panel",
        emit_instance_body=panel_scad_body,
        resolve_use_include=_panel_include,
        build_stl_defines=panel_stl_defines,
        scad_path=_panel_scad,
        bom_entry_extras=lambda part: {
            "notes": (
                f"Blank panel {part['span_width_units']}x{part['span_height_units']} HR units; "
                f"depth {part['depth_mm']} mm"
            )
        },
    ),
}


def handler_for(type_name: str) -> PartTypeHandler:
    try:
        return PART_HANDLERS[type_name]
    except KeyError as exc:
        raise ValueError(f"Unknown part type: {type_name}") from exc
