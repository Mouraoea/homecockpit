"""Shared full-pipeline orchestration for mechanical module builds."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

MECHANICAL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = MECHANICAL_ROOT / "scripts"


def default_output_dir(module_id: str, repo_root: Path | None = None) -> Path:
    root = repo_root or (MECHANICAL_ROOT.parent.parent)
    return root / "build" / "mechanical" / module_id


def validate_module_id(module_id: str) -> None:
    sys.path.insert(0, str(MECHANICAL_ROOT / "lib"))
    from hr_convert import load_module_definition  # noqa: WPS433

    load_module_definition(module_id)


def list_known_modules() -> list[str]:
    sys.path.insert(0, str(MECHANICAL_ROOT / "lib"))
    from hr_convert import list_known_modules as _list_known_modules  # noqa: WPS433

    return _list_known_modules()


def run_build_pipeline(
    module_id: str,
    output_dir: Path,
    *,
    skip_render: bool = False,
) -> int:
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    steps: list[tuple[str, list[str]]] = [
        ("convert_module.py", ["--module", module_id, "--output", str(output_dir)]),
    ]
    if skip_render:
        steps.append(("build_bom.py", ["--input", str(output_dir)]))
    else:
        steps.extend(
            [
                ("generate_homeracker.py", ["--input", str(output_dir)]),
                ("build_bom.py", ["--input", str(output_dir)]),
                ("export_assembly.py", ["--input", str(output_dir)]),
            ]
        )

    for script, step_args in steps:
        cmd = [sys.executable, str(SCRIPTS_DIR / script), *step_args]
        print(f"\n>> {' '.join(cmd)}")
        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            return result.returncode

    print(f"\nDone. Output: {output_dir}")
    print("  build_spec.json  - topology and splits")
    print("  assembly.scad    - OpenSCAD preview (use open_assembly.bat)")
    if not skip_render:
        print("  assembly.stl     - 3D preview mesh")
        print("  parts/*.stl      - printable parts")
        print("  bom.json / bom.csv")
        print("  manifest.json")
    return 0
