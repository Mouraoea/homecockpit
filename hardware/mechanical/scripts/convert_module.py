#!/usr/bin/env python3
"""Convert a cockpit module definition to build_spec.json and assembly.scad."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent.parent / "lib"
sys.path.insert(0, str(LIB_DIR))

from emit_openscad_launcher import emit_openscad_launchers  # noqa: E402
from hr_convert import module_to_build_spec, write_build_spec  # noqa: E402
from hr_faces import FaceHeightBudgetExceeded  # noqa: E402
from hr_scad_emit import emit_assembly_scad  # noqa: E402

MECHANICAL_ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert module YAML to HomeRacker build artifacts.")
    parser.add_argument("--module", required=True, help="Module id from modules/*.yaml")
    parser.add_argument("--output", required=True, type=Path, help="Output directory")
    parser.add_argument(
        "--modules-dir",
        type=Path,
        default=MECHANICAL_ROOT / "modules",
        help="Directory containing module YAML files and settings.yaml",
    )
    args = parser.parse_args()

    try:
        build_spec = module_to_build_spec(args.module, args.modules_dir)
    except FaceHeightBudgetExceeded as exc:
        print(f"WARNING: {exc}", file=sys.stderr)
        return 1

    write_build_spec(build_spec, args.output)
    emit_assembly_scad(build_spec, args.output, MECHANICAL_ROOT)
    emit_openscad_launchers(args.output)

    print(f"Wrote build_spec.json, assembly.scad, and open_assembly launchers to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
