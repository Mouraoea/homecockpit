#!/usr/bin/env python3
"""Orchestrate full module generation: convert, render, BOM, manifest."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent


def run_step(script: str, args: list[str]) -> int:
    cmd = [sys.executable, str(SCRIPTS_DIR / script), *args]
    print(f"\n>> {' '.join(cmd)}")
    result = subprocess.run(cmd, check=False)
    return result.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a HomeRacker module (full pipeline).")
    parser.add_argument("--module", required=True, help="Module id from module_map.yaml")
    parser.add_argument("--output", required=True, type=Path, help="Output directory")
    parser.add_argument("--skip-render", action="store_true", help="Only convert + BOM (no OpenSCAD)")
    args = parser.parse_args()

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    steps = [
        ("convert_module.py", ["--module", args.module, "--output", str(output)]),
    ]
    if not args.skip_render:
        steps.extend(
            [
                ("generate_homeracker.py", ["--input", str(output)]),
                ("build_bom.py", ["--input", str(output)]),
                ("export_assembly.py", ["--input", str(output)]),
            ]
        )
    else:
        steps.append(("build_bom.py", ["--input", str(output)]))

    for script, step_args in steps:
        code = run_step(script, step_args)
        if code != 0:
            return code

    print(f"\nDone. Artifacts in {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
