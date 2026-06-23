#!/usr/bin/env python3
"""Orchestrate full module generation: convert, render, BOM, manifest."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent.parent / "lib"
sys.path.insert(0, str(LIB_DIR))

from build_pipeline import default_output_dir, run_build_pipeline  # noqa: E402

MECHANICAL_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = MECHANICAL_ROOT.parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a HomeRacker module (full pipeline).")
    parser.add_argument("--module", required=True, help="Module id from modules/*.yaml")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output directory (default: build/mechanical/<module>/)",
    )
    parser.add_argument("--skip-render", action="store_true", help="Only convert + BOM (no OpenSCAD)")
    args = parser.parse_args()

    output = (args.output or default_output_dir(args.module, REPO_ROOT)).resolve()
    return run_build_pipeline(args.module, output, skip_render=args.skip_render)


if __name__ == "__main__":
    raise SystemExit(main())
