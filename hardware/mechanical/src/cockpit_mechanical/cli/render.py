#!/usr/bin/env python3
"""Render HomeRacker STLs from build_spec.json via OpenSCAD."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cockpit_mechanical.cli._common import load_build_spec, resolve_io_dirs
from cockpit_mechanical.pipeline import run_render
from cockpit_mechanical.stale_check import warn_if_build_spec_stale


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

    input_dir, output_dir = resolve_io_dirs(args.input, args.output)
    build_spec = load_build_spec(input_dir)
    warn_if_build_spec_stale(build_spec, input_dir)

    try:
        run_render(input_dir, output_dir)
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
