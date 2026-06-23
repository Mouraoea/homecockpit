#!/usr/bin/env python3
"""Build a mechanical module from the repository root.

Usage:
    python build_model.py <module_name>

Example:
    python build_model.py module_radio_wide

Runs convert, OpenSCAD render, BOM, and manifest into build/mechanical/<module_name>/.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
MECHANICAL_LIB = REPO_ROOT / "hardware" / "mechanical" / "lib"
sys.path.insert(0, str(MECHANICAL_LIB))

from build_pipeline import (  # noqa: E402
    default_output_dir,
    list_known_modules,
    run_build_pipeline,
    validate_module_id,
)


def main() -> int:
    known = list_known_modules()
    parser = argparse.ArgumentParser(
        description="Build a HomeRacker module (YAML to STLs + BOM).",
        epilog=f"Known modules: {', '.join(known) or '(none)'}",
    )
    parser.add_argument(
        "module",
        help="Module id (from id: field in hardware/mechanical/modules/*.yaml)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output directory (default: build/mechanical/<module>/)",
    )
    parser.add_argument(
        "--skip-render",
        action="store_true",
        help="Skip OpenSCAD; only convert YAML and write BOM from build_spec",
    )
    args = parser.parse_args()

    try:
        validate_module_id(args.module)
    except KeyError:
        print(
            f"Unknown module '{args.module}'. Known: {', '.join(known)}",
            file=sys.stderr,
        )
        return 1
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 1

    output = (args.output or default_output_dir(args.module, REPO_ROOT)).resolve()
    print(f"Building {args.module} -> {output}")
    return run_build_pipeline(args.module, output, skip_render=args.skip_render)


if __name__ == "__main__":
    raise SystemExit(main())
