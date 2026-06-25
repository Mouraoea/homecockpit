#!/usr/bin/env python3
"""Build a mechanical module from the repository root.

Usage:
    python build_model.py <module_name>
    python build_model.py <module_name> --panels-only top

Example:
    python build_model.py module_radio_wide
    python build_model.py module_prototyping --panels-only top

Runs convert, OpenSCAD render, BOM, and manifest into build/mechanical/<module_name>/.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cockpit_mechanical.convert import normalize_panel_sides
from cockpit_mechanical.paths import default_build_dir
from cockpit_mechanical.pipeline import list_known_modules, run_build_pipeline, validate_module_id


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
    parser.add_argument(
        "--panels-only",
        nargs="+",
        metavar="SIDE",
        help=(
            "Build only panel STLs for the given module side(s) "
            "(front, back, left, right, top, bottom). Skips frame parts and assembly.stl."
        ),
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

    panels_only = None
    if args.panels_only:
        try:
            panels_only = normalize_panel_sides(args.panels_only)
        except ValueError as exc:
            print(exc, file=sys.stderr)
            return 1

    output = (args.output or default_build_dir(args.module)).resolve()
    print(f"Building {args.module} -> {output}")
    return run_build_pipeline(
        args.module,
        output,
        skip_render=args.skip_render,
        panels_only=panels_only,
    )


if __name__ == "__main__":
    raise SystemExit(main())
