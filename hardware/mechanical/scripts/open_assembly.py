#!/usr/bin/env python3
"""Open a generated assembly.scad in OpenSCAD with OPENSCADPATH configured."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent.parent / "lib"
sys.path.insert(0, str(LIB_DIR))

from openscad_env import find_openscad_exe, openscadpath_for_gui  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Launch OpenSCAD GUI for assembly.scad with BOSL2 on OPENSCADPATH."
    )
    parser.add_argument(
        "directory",
        type=Path,
        nargs="?",
        default=Path("build/mechanical/module_radio"),
        help="Directory containing assembly.scad (default: build/mechanical/module_radio)",
    )
    args = parser.parse_args()

    assembly_dir = args.directory.resolve()
    assembly = assembly_dir / "assembly.scad"
    if not assembly.is_file():
        print(f"Missing {assembly}", file=sys.stderr)
        return 1

    env = os.environ.copy()
    env["OPENSCADPATH"] = openscadpath_for_gui()
    openscad = find_openscad_exe()

    print(f"OPENSCADPATH={env['OPENSCADPATH']}")
    print(f"Opening {assembly}")
    subprocess.Popen([str(openscad), str(assembly)], env=env)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
