#!/usr/bin/env python3
"""Render HomeRacker STLs from build_spec.json via OpenSCAD."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent.parent / "lib"
sys.path.insert(0, str(LIB_DIR))

from openscad_env import homeracker_root  # noqa: E402
from openscad_render import render_scad  # noqa: E402
from stale_build_check import warn_if_build_spec_stale  # noqa: E402

MECHANICAL_ROOT = Path(__file__).resolve().parent.parent
CORE_PARTS = homeracker_root() / "models" / "core" / "parts"


def render_parts(build_spec: dict, output_dir: Path) -> list[Path]:
    parts_dir = output_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[Path] = []

    for part in build_spec["parts"]:
        sku = part["sku"]
        stl_path = parts_dir / f"{sku}.stl"

        if part["type"] == "connector":
            render_scad(
                CORE_PARTS / "connector.scad",
                stl_path,
                defines={
                    "dimensions": part["dimensions"],
                    "directions": part["directions"],
                    "optimal_orientation": True,
                },
            )
        elif part["type"] == "support":
            render_scad(
                CORE_PARTS / "support.scad",
                stl_path,
                defines={"units": part["units"]},
            )
        elif part["type"] == "lockpin":
            render_scad(CORE_PARTS / "lockpin.scad", stl_path)
        elif part["type"] == "face":
            sx, sy, sz = part["size_mm"]
            cut = part.get("corner_cutout", {})
            if part.get("clip_segment"):
                render_scad(
                    LIB_DIR / "face_segment.scad",
                    stl_path,
                    defines={
                        "size_x": sx,
                        "size_y": sy,
                        "size_z": sz,
                        "span_u": part["span_width_units"],
                        "full_span_v": part["full_span_v_units"],
                        "seg_span_v": part["seg_span_v_units"],
                        "v_offset_units": part["v_offset_units"],
                        "cut_side": cut.get("side_mm", 30.1),
                        "cut_width": cut.get("width_mm", 17.2),
                        "thin_axis": f'"{part["thin_axis"]}"',
                    },
                )
            else:
                render_scad(
                    LIB_DIR / "face_blank.scad",
                    stl_path,
                    defines={
                        "size_x": sx,
                        "size_y": sy,
                        "size_z": sz,
                        "span_u": part["span_width_units"],
                        "span_v": part["span_height_units"],
                        "cut_side": cut.get("side_mm", 30.1),
                        "cut_width": cut.get("width_mm", 17.2),
                    },
                )
        else:
            continue

        rendered.append(stl_path)
        print(f"  parts/{sku}.stl")

    return rendered


def main() -> int:
    parser = argparse.ArgumentParser(description="Render assembly and printable part STLs.")
    parser.add_argument("--input", required=True, type=Path, help="Directory with build_spec.json")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output directory (defaults to --input)",
    )
    args = parser.parse_args()

    input_dir = args.input.resolve()
    output_dir = (args.output or args.input).resolve()
    spec_path = input_dir / "build_spec.json"
    if not spec_path.is_file():
        print(f"Missing {spec_path}", file=sys.stderr)
        return 1

    with spec_path.open(encoding="utf-8") as handle:
        build_spec = json.load(handle)

    warn_if_build_spec_stale(build_spec, input_dir)

    assembly_scad = input_dir / "assembly.scad"
    if not assembly_scad.is_file():
        print(f"Missing {assembly_scad}", file=sys.stderr)
        return 1

    print("Rendering assembly.stl ...")
    render_scad(assembly_scad, output_dir / "assembly.stl")
    print("  assembly.stl")

    print("Rendering printable parts ...")
    render_parts(build_spec, output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
