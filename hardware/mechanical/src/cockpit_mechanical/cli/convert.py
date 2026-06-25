#!/usr/bin/env python3
"""Convert a cockpit module definition to build_spec.json and assembly.scad."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cockpit_mechanical.panels import PanelHeightBudgetExceeded
from cockpit_mechanical.paths import MODULES_DIR
from cockpit_mechanical.pipeline import run_convert


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert module YAML to HomeRacker build artifacts.")
    parser.add_argument("--module", required=True, help="Module id from modules/*.yaml")
    parser.add_argument("--output", required=True, type=Path, help="Output directory")
    parser.add_argument(
        "--modules-dir",
        type=Path,
        default=MODULES_DIR,
        help="Directory containing module YAML files and settings.yaml",
    )
    args = parser.parse_args()

    try:
        run_convert(args.module, args.output, args.modules_dir)
    except PanelHeightBudgetExceeded as exc:
        print(f"WARNING: {exc}", file=sys.stderr)
        return 1

    print(
        f"Wrote build_spec.json, assembly.scad, and open_assembly launchers to {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
