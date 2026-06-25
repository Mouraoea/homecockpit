#!/usr/bin/env python3
"""Build a HomeRacker module (full pipeline)."""

from __future__ import annotations

import argparse
import sys

from cockpit_mechanical.convert import normalize_panel_sides
from cockpit_mechanical.paths import default_build_dir
from cockpit_mechanical.pipeline import list_known_modules, run_build_pipeline, validate_module_id


def main() -> int:
    known = list_known_modules()
    parser = argparse.ArgumentParser(
        description="Build a HomeRacker module (YAML to STLs + BOM).",
        epilog=f"Known modules: {', '.join(known) or '(none)'}",
    )
    parser.add_argument("--module", required=True, help="Module id from modules/*.yaml")
    parser.add_argument(
        "--output",
        type=__import__("pathlib").Path,
        default=None,
        help="Output directory (default: build/mechanical/<module>/)",
    )
    parser.add_argument("--skip-render", action="store_true", help="Only convert + BOM (no OpenSCAD)")
    parser.add_argument(
        "--panels-only",
        nargs="+",
        metavar="SIDE",
        help="Build only panel STLs for the given side(s); skips frame parts and assembly.stl",
    )
    args = parser.parse_args()

    try:
        validate_module_id(args.module)
    except KeyError:
        print(f"Unknown module '{args.module}'. Known: {', '.join(known)}", file=sys.stderr)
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
