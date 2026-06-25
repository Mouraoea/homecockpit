"""Emit OpenSCAD assembly files from build specs."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from cockpit_mechanical.openscad.env import openscadpath_for_gui
from cockpit_mechanical.parts.context import PartContext
from cockpit_mechanical.parts.registry import handler_for


def _relative_scad_path(from_dir: Path, target: Path) -> str:
    rel = os.path.relpath(target.resolve(), from_dir.resolve())
    return rel.replace("\\", "/")


def _assembly_use_includes(instances: list[dict[str, Any]], ctx: PartContext, output_dir: Path) -> list[str]:
    seen: set[str] = set()
    includes: list[str] = []
    face_needs_segment = any(
        inst["type"] == "face" and inst.get("clip_segment") for inst in instances
    )
    for inst in instances:
        if inst["type"] == "face":
            paths = [ctx.face_blank_scad()]
            if face_needs_segment:
                paths.append(ctx.face_segment_scad())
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
    lines = [
        f"    // {inst['id']}",
        f"    translate([{tx}, {ty}, {tz}])",
    ]
    if inst["rotation"] != [0, 0, 0]:
        lines.append(f"    rotate([{rx}, {ry}, {rz}])")
    lines.append(f"    {handler.emit_instance_body(inst, ctx)}")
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


def emit_face_segment_scad(
    face_spec: dict[str, Any],
    output_dir: Path,
    mechanical_root: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    ctx = PartContext(mechanical_root=mechanical_root, build_spec=face_spec, output_dir=output_dir)
    libpath = openscadpath_for_gui().replace("\\", "/")

    sx, sy, sz = face_spec["size_mm"]
    cut = face_spec.get("corner_cutout", {})
    side = cut.get("side_mm", 30.1)
    width = cut.get("width_mm", 17.2)
    thin_axis = face_spec["thin_axis"]

    segment_lib = _relative_scad_path(output_dir, ctx.face_segment_scad())
    lines = [
        "// Auto-generated face segment",
        f"// Face spec: {face_spec['id']}",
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
        "face_segment(",
        f"  size_x={sx}, size_y={sy}, size_z={sz},",
        f"  span_u={face_spec['span_u']},",
        f"  full_span_v={face_spec['full_span_v']},",
        f"  seg_span_v={face_spec['seg_span_v']},",
        f"  v_offset_units={face_spec['v_offset_units']},",
        f"  cut_side={side}, cut_width={width},",
        f'  thin_axis="{thin_axis}",',
        ");",
        "",
    ]

    path = output_dir / "face_segment.scad"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
