"""Emit OpenSCAD assembly files from build specs."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from cockpit_mechanical.openscad.env import openscadpath_for_gui
from cockpit_mechanical.parts.context import PartContext
from cockpit_mechanical.parts.registry import handler_for
from cockpit_mechanical.scad.assembly_colors import preview_color_for_instance
from cockpit_mechanical.scad.debug_coords_emit import (
    debug_frames_for_panel,
    emit_debug_frame_lines,
    normalize_debug_settings,
)


def _relative_scad_path(from_dir: Path, target: Path) -> str:
    rel = os.path.relpath(target.resolve(), from_dir.resolve())
    return rel.replace("\\", "/")


def _assembly_use_includes(instances: list[dict[str, Any]], ctx: PartContext, output_dir: Path) -> list[str]:
    seen: set[str] = set()
    includes: list[str] = []
    panel_needs_segment = any(
        inst["type"] == "panel" and inst.get("clip_segment") for inst in instances
    )
    for inst in instances:
        if inst["type"] == "panel":
            paths = [ctx.panel_blank_scad()]
            if panel_needs_segment:
                paths.append(ctx.panel_segment_scad())
            for path in paths:
                key = str(path.resolve())
                if key in seen:
                    continue
                seen.add(key)
                includes.append(_relative_scad_path(output_dir, path))
            continue
        handler = handler_for(inst["type"])
        if handler.resolve_use_include is None:
            continue
        path = handler.resolve_use_include(ctx)
        key = str(path.resolve())
        if key in seen:
            continue
        seen.add(key)
        includes.append(_relative_scad_path(output_dir, path))
    return includes


def _emit_instance_lines(inst: dict[str, Any], ctx: PartContext) -> list[str]:
    handler = handler_for(inst["type"])
    tx, ty, tz = inst["position"]
    rx, ry, rz = inst["rotation"]
    body = handler.emit_instance_body(inst, ctx)
    if not body:
        return [f"    // {inst['id']} (no geometry)"]

    color = preview_color_for_instance(inst, ctx.build_spec.get("assembly_preview"))
    lines = [
        f"    // {inst['id']}",
        f"    translate([{tx}, {ty}, {tz}])",
    ]
    if inst["rotation"] != [0, 0, 0]:
        lines.append(f"    rotate([{rx}, {ry}, {rz}])")
    if color:
        lines.append(f'    color("{color}") {{')
        lines.append(f"      {body}")
        lines.append("    }")
    else:
        lines.append(f"    {body}")
    return lines


def emit_assembly_scad(build_spec: dict[str, Any], output_dir: Path, mechanical_root: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    module_id = build_spec["module_id"]
    ctx = PartContext(mechanical_root=mechanical_root, build_spec=build_spec, output_dir=output_dir)
    instances = build_spec["instances"]
    libpath = openscadpath_for_gui().replace("\\", "/")

    lines = [
        "// Auto-generated HomeRacker module assembly",
        f"// Module: {module_id}",
        "//",
        "// OpenSCAD GUI requires BOSL2 on OPENSCADPATH (HomeRacker + homeracker core libs).",
        "// Do NOT open this file by double-click — nested vendor includes also need OPENSCADPATH.",
        "//",
        f"//   OPENSCADPATH = {libpath}",
        "//",
        "// Windows: run open_assembly.bat in this folder",
        "// Or:    cockpit-mechanical-open <this-directory>",
        "",
        "include <BOSL2/std.scad>",
    ]
    for include in _assembly_use_includes(instances, ctx, output_dir):
        lines.append(f"use <{include}>")

    debug_settings = normalize_debug_settings(build_spec.get("assembly_preview"))
    if debug_settings["enabled"]:
        debug_lib = _relative_scad_path(output_dir, mechanical_root / "scad" / "debug_coords.scad")
        lines.append(f'use <{debug_lib}>')

    lines.extend(
        [
            "",
            "$fn = 64;",
            "",
            f"module {module_id}_assembly() {{",
            "  union() {",
        ]
    )

    for inst in instances:
        lines.extend(_emit_instance_lines(inst, ctx))

    if debug_settings["enabled"]:
        debug_frames: list[dict[str, Any]] = []
        for inst in instances:
            if inst.get("type") != "panel":
                continue
            debug_frames.extend(debug_frames_for_panel(inst))
        if debug_frames:
            lines.append("    // Debug panel-local uv frames (% modifier, preview only)")
            lines.extend(
                emit_debug_frame_lines(
                    debug_frames,
                    axis_length_mm=debug_settings["axis_length_mm"],
                    axis_radius_mm=debug_settings["axis_radius_mm"],
                )
            )

    lines.extend(
        [
            "  }",
            "}",
            "",
            f"{module_id}_assembly();",
            "",
        ]
    )

    path = output_dir / "assembly.scad"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def emit_panel_segment_scad(
    panel_spec: dict[str, Any],
    output_dir: Path,
    mechanical_root: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    ctx = PartContext(mechanical_root=mechanical_root, build_spec=panel_spec, output_dir=output_dir)
    libpath = openscadpath_for_gui().replace("\\", "/")

    sx, sy, sz = panel_spec["size_mm"]
    cut = panel_spec.get("corner_cutout", {})
    side = cut.get("side_mm", 30.1)
    width = cut.get("width_mm", 17.2)
    thin_axis = panel_spec["thin_axis"]

    segment_lib = _relative_scad_path(output_dir, ctx.panel_segment_scad())
    lines = [
        "// Auto-generated panel segment",
        f"// Panel spec: {panel_spec['id']}",
        "//",
        "// OpenSCAD GUI requires BOSL2 on OPENSCADPATH (HomeRacker + homeracker core libs).",
        "//",
        f"//   OPENSCADPATH = {libpath}",
        "//",
        "include <BOSL2/std.scad>",
        f"use <{segment_lib}>",
        "",
        "$fn = 64;",
        "",
        "panel_segment(",
        f"  size_x={sx}, size_y={sy}, size_z={sz},",
        f"  span_u={panel_spec['span_u']},",
        f"  full_span_v={panel_spec['full_span_v']},",
        f"  seg_span_v={panel_spec['seg_span_v']},",
        f"  v_offset_units={panel_spec['v_offset_units']},",
        f"  cut_side={side}, cut_width={width},",
        f'  thin_axis="{thin_axis}",',
        ");",
        "",
    ]

    path = output_dir / "panel_segment.scad"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
