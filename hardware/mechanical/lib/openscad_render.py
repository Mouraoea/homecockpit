"""OpenSCAD rendering helpers (wraps vendored scadm toolchain)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from openscad_env import find_openscad_exe, libraries_dir


def render_scad(
    scad_file: Path,
    output_file: Path,
    *,
    defines: dict[str, str | int | float | bool] | None = None,
) -> None:
    scad_file = scad_file.resolve()
    output_file = output_file.resolve()
    output_file.parent.mkdir(parents=True, exist_ok=True)

    openscad = find_openscad_exe()
    env = os.environ.copy()
    env["OPENSCADPATH"] = str(libraries_dir())

    cmd: list[str] = [str(openscad), "-o", str(output_file), str(scad_file), "--export-format=binstl"]
    for key, value in (defines or {}).items():
        if isinstance(value, bool):
            rendered = "true" if value else "false"
        else:
            rendered = str(value)
        cmd.extend(["-D", f"{key}={rendered}"])

    result = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
    if result.returncode != 0 or not output_file.is_file() or output_file.stat().st_size == 0:
        message = result.stderr or result.stdout or "unknown OpenSCAD error"
        raise RuntimeError(f"OpenSCAD render failed for {scad_file.name}: {message}")
