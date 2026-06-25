#!/usr/bin/env python3
"""Export manifest.json for 3D preview from generated artifacts."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cockpit_mechanical.cli._common import resolve_io_dirs
from cockpit_mechanical.pipeline import run_manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Write manifest.json for STL viewer.")
    parser.add_argument("--input", required=True, type=Path, help="Directory with build artifacts")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output directory (defaults to --input)",
    )
    args = parser.parse_args()

    input_dir, output_dir = resolve_io_dirs(args.input, args.output)

    for path in (input_dir / "build_spec.json", input_dir / "bom.json"):
        if not path.is_file():
            print(f"Missing {path}", file=sys.stderr)
            return 1

    try:
        run_manifest(input_dir, output_dir)
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 1

    print(f"Wrote {output_dir / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
