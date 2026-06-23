"""Emit OpenSCAD assembly files from build specs."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from openscad_env import openscadpath_for_gui


def _relative_scad_path(from_dir: Path, target: Path) -> str:
    rel = os.path.relpath(target.resolve(), from_dir.resolve())
    return rel.replace("\\", "/")


def emit_assembly_scad(build_spec: dict[str, Any], output_dir: Path, mechanical_root: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    module_id = build_spec["module_id"]
    homeracker_core = mechanical_root / "vendor" / "homeracker" / "models" / "core" / "main.scad"
    core_include = _relative_scad_path(output_dir, homeracker_core)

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
        f"use <{core_include}>",
        "",
        "$fn = 64;",
        "",
        f"module {module_id}_assembly() {{",
        "  union() {",
    ]

    for inst in build_spec["instances"]:
        pos = inst["position"]
        rot = inst["rotation"]
        tx, ty, tz = pos
        rx, ry, rz = rot
        lines.append(f"    // {inst['id']}")
        lines.append(f"    translate([{tx}, {ty}, {tz}])")
        if rot != [0, 0, 0]:
            lines.append(f"    rotate([{rx}, {ry}, {rz}])")
        if inst["type"] == "connector":
            lines.append(
                f"    connector({inst['dimensions']}, {inst['directions']}, \"none\", false);"
            )
        elif inst["type"] == "support":
            lines.append(f"    support(units={inst['units']});")
        else:
            raise ValueError(f"Unknown instance type: {inst['type']}")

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
