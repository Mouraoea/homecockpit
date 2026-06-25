#!/usr/bin/env python3
"""Build a clipped face segment from the repository root.

Usage:
    python build_face.py <face_spec_id>

Example:
    python build_face.py top_upper_5u

Runs generate_face.py on hardware/mechanical/faces/<id>.yaml
into build/mechanical/faces/<id>/.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
MECHANICAL_ROOT = REPO_ROOT / "hardware" / "mechanical"
MECHANICAL_LIB = MECHANICAL_ROOT / "lib"
FACES_DIR = MECHANICAL_ROOT / "faces"
SCRIPTS_DIR = MECHANICAL_ROOT / "scripts"

sys.path.insert(0, str(MECHANICAL_LIB))

from hr_face_convert import list_known_face_specs  # noqa: E402


def default_output_dir(face_id: str) -> Path:
    return REPO_ROOT / "build" / "mechanical" / "faces" / face_id


def main() -> int:
    known = list_known_face_specs(FACES_DIR)
    parser = argparse.ArgumentParser(
        description="Build a clipped face segment (YAML to SCAD + STL).",
        epilog=f"Known face specs: {', '.join(known) or '(none)'}",
    )
    parser.add_argument(
        "face_id",
        help="Face spec id (from id: field in hardware/mechanical/faces/*.yaml)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output directory (default: build/mechanical/faces/<id>/)",
    )
    parser.add_argument(
        "--skip-render",
        action="store_true",
        help="Skip OpenSCAD STL render",
    )
    args = parser.parse_args()

    if args.face_id not in known:
        print(
            f"Unknown face spec '{args.face_id}'. Known: {', '.join(known)}",
            file=sys.stderr,
        )
        return 1

    face_spec_path = FACES_DIR / f"{args.face_id}.yaml"
    if not face_spec_path.is_file():
        print(f"Missing {face_spec_path}", file=sys.stderr)
        return 1

    output = (args.output or default_output_dir(args.face_id)).resolve()
    cmd = [
        sys.executable,
        str(SCRIPTS_DIR / "generate_face.py"),
        "--face-spec",
        str(face_spec_path),
        "--output",
        str(output),
    ]
    if args.skip_render:
        cmd.append("--skip-render")

    print(f"Building {args.face_id} -> {output}")
    result = subprocess.run(cmd, check=False)
    if result.returncode == 0:
        print(f"\nDone. Output: {output}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
