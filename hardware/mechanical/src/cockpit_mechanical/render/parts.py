"""Render printable part STLs from build_spec.json."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cockpit_mechanical.openscad.render import render_scad
from cockpit_mechanical.parts.context import PartContext
from cockpit_mechanical.parts.registry import handler_for


def render_parts(
    build_spec: dict[str, Any],
    output_dir: Path,
    mechanical_root: Path,
) -> list[Path]:
    parts_dir = output_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[Path] = []
    ctx = PartContext(
        mechanical_root=mechanical_root,
        build_spec=build_spec,
        output_dir=output_dir,
    )

    for part in build_spec["parts"]:
        handler = handler_for(part["type"])
        if not handler.renders_stl or handler.scad_path is None:
            continue

        sku = part["sku"]
        stl_path = parts_dir / f"{sku}.stl"
        scad_path = handler.scad_path(part, ctx)
        defines = handler.build_stl_defines(part, ctx) if handler.build_stl_defines else None
        render_scad(scad_path, stl_path, defines=defines)
        rendered.append(stl_path)
        print(f"  parts/{sku}.stl")

    return rendered


def render_assembly(input_dir: Path, output_dir: Path) -> Path:
    assembly_scad = input_dir / "assembly.scad"
    if not assembly_scad.is_file():
        raise FileNotFoundError(f"Missing {assembly_scad}")
    stl_path = output_dir / "assembly.stl"
    print("Rendering assembly.stl ...")
    render_scad(assembly_scad, stl_path)
    print("  assembly.stl")
    return stl_path
