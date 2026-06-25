#!/usr/bin/env python3
"""Build BOM artifacts from build_spec.json."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cockpit_mechanical.cli._common import load_build_spec, resolve_io_dirs
from cockpit_mechanical.pipeline import run_bom
from cockpit_mechanical.stale_check import warn_if_build_spec_stale


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate BOM from build_spec.json.")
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

    run_bom(input_dir, output_dir)
    print(f"Wrote bom.json and bom.csv to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
