"""Emit OpenSCAD assembly files from build specs."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openscad_env import openscadpath_for_gui


def _relative_scad_path(from_dir: Path, target: Path) -> str:
    rel = os.path.relpath(target.resolve(), from_dir.resolve())
    return rel.replace("\\", "/")


@dataclass(frozen=True)
class EmitContext:
    mechanical_root: Path
    output_dir: Path
    build_spec: dict[str, Any]

    def rel(self, target: Path) -> str:
        return _relative_scad_path(self.output_dir, target)

    def face_corner_cutout(self) -> dict[str, Any]:
        return self.build_spec.get("face_corner_cutout", {})


InstanceBodyEmitter = Callable[[dict[str, Any], EmitContext], str]
UseIncludeResolver = Callable[[EmitContext], Path]


@dataclass(frozen=True)
class InstanceTypeEmitter:
    """OpenSCAD emission for one build_spec instance type."""

    emit_body: InstanceBodyEmitter
    use_include: UseIncludeResolver | None = None


def _homeracker_core_path(ctx: EmitContext) -> Path:
    return ctx.mechanical_root / "vendor" / "homeracker" / "models" / "core" / "main.scad"


def _face_blank_path(ctx: EmitContext) -> Path:
    return ctx.mechanical_root / "lib" / "face_blank.scad"


def _face_segment_path(ctx: EmitContext) -> Path:
    return ctx.mechanical_root / "lib" / "face_segment.scad"


def _emit_connector_body(inst: dict[str, Any], _ctx: EmitContext) -> str:
    return f'connector({inst["dimensions"]}, {inst["directions"]}, "none", false);'


def _emit_support_body(inst: dict[str, Any], _ctx: EmitContext) -> str:
    return f"support(units={inst['units']});"


def _emit_face_body(inst: dict[str, Any], ctx: EmitContext) -> str:
    sx, sy, sz = inst["size_mm"]
    defaults = ctx.face_corner_cutout()
    cut = inst.get("corner_cutout", defaults)
    side = cut.get("side_mm", defaults.get("side_mm", 30.1))
    width = cut.get("width_mm", defaults.get("width_mm", 17.2))
    span_u, span_v = inst["span_units"]

    if inst.get("clip_segment"):
        full_span_v = inst.get("full_span_v_units", span_v)
        seg_span_v = inst["seg_span_v_units"]
        v_offset = inst["v_offset_units"]
        thin_axis = inst.get("thin_axis", "z")
        return (
            f"face_segment(size_x={sx}, size_y={sy}, size_z={sz}, "
            f"span_u={span_u}, full_span_v={full_span_v}, "
            f"seg_span_v={seg_span_v}, v_offset_units={v_offset}, "
            f"cut_side={side}, cut_width={width}, "
            f'thin_axis="{thin_axis}");'
        )

    return (
        f"face_blank(size_x={sx}, size_y={sy}, size_z={sz}, "
        f"span_u={span_u}, span_v={span_v}, "
        f"cut_side={side}, cut_width={width});"
    )


INSTANCE_EMITTERS: dict[str, InstanceTypeEmitter] = {
    "connector": InstanceTypeEmitter(_emit_connector_body, _homeracker_core_path),
    "support": InstanceTypeEmitter(_emit_support_body, _homeracker_core_path),
    "face": InstanceTypeEmitter(_emit_face_body, _face_blank_path),
}


def _emitter_for(instance_type: str) -> InstanceTypeEmitter:
    try:
        return INSTANCE_EMITTERS[instance_type]
    except KeyError as exc:
        raise ValueError(f"Unknown instance type: {instance_type}") from exc


def _assembly_use_includes(instances: list[dict[str, Any]], ctx: EmitContext) -> list[str]:
    seen: set[str] = set()
    includes: list[str] = []
    face_needs_segment = any(
        inst["type"] == "face" and inst.get("clip_segment") for inst in instances
    )
    for inst in instances:
        if inst["type"] == "face":
            paths = [_face_blank_path(ctx)]
            if face_needs_segment:
                paths.append(_face_segment_path(ctx))
            for path in paths:
                key = str(path.resolve())
                if key in seen:
                    continue
                seen.add(key)
                includes.append(ctx.rel(path))
            continue
        emitter = _emitter_for(inst["type"])
        if emitter.use_include is None:
            continue
        path = emitter.use_include(ctx)
        key = str(path.resolve())
        if key in seen:
            continue
        seen.add(key)
        includes.append(ctx.rel(path))
    return includes


def _emit_instance_lines(inst: dict[str, Any], ctx: EmitContext) -> list[str]:
    emitter = _emitter_for(inst["type"])
    tx, ty, tz = inst["position"]
    rx, ry, rz = inst["rotation"]
    lines = [
        f"    // {inst['id']}",
        f"    translate([{tx}, {ty}, {tz}])",
    ]
    if inst["rotation"] != [0, 0, 0]:
        lines.append(f"    rotate([{rx}, {ry}, {rz}])")
    lines.append(f"    {emitter.emit_body(inst, ctx)}")
    return lines


def emit_assembly_scad(build_spec: dict[str, Any], output_dir: Path, mechanical_root: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    module_id = build_spec["module_id"]
    ctx = EmitContext(mechanical_root=mechanical_root, output_dir=output_dir, build_spec=build_spec)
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
        "// Or:    python hardware/mechanical/scripts/open_assembly.py <this-directory>",
        "",
        "include <BOSL2/std.scad>",
    ]
    for include in _assembly_use_includes(instances, ctx):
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
    """Emit a standalone face_segment.scad for preview and STL rendering."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ctx = EmitContext(mechanical_root=mechanical_root, output_dir=output_dir, build_spec=face_spec)
    libpath = openscadpath_for_gui().replace("\\", "/")

    sx, sy, sz = face_spec["size_mm"]
    cut = face_spec.get("corner_cutout", {})
    side = cut.get("side_mm", 30.1)
    width = cut.get("width_mm", 17.2)
    thin_axis = face_spec["thin_axis"]

    segment_lib = ctx.rel(_face_segment_path(ctx))
    lines = [
        "// Auto-generated face segment",
        f"// Face spec: {face_spec['id']}",
        "//",
        "// OpenSCAD GUI requires BOSL2 on OPENSCADPATH (HomeRacker + homeracker core libs).",
        "//",
        f"//   OPENSCADPATH = {libpath}",
        "//",
        "// Windows: run open_assembly.bat in this folder",
        "// Or:    python hardware/mechanical/scripts/open_assembly.py <this-directory>",
        "",
        "include <BOSL2/std.scad>",
        f"use <{segment_lib}>",
        "",
        "$fn = 64;",
        "",
        f"face_segment(",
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
