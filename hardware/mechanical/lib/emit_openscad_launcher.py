"""Write helper scripts to open generated assemblies in OpenSCAD with BOSL2 available."""

from __future__ import annotations

from pathlib import Path

from openscad_env import find_openscad_exe, openscadpath_for_gui


def emit_openscad_launchers(output_dir: Path, assembly_name: str = "assembly.scad") -> list[Path]:
    """Create open_assembly.bat / .ps1 next to assembly.scad."""
    output_dir.mkdir(parents=True, exist_ok=True)
    assembly = output_dir / assembly_name
    openscad = find_openscad_exe().resolve()
    libpath = openscadpath_for_gui()

    bat = output_dir / "open_assembly.bat"
    bat.write_text(
        "\n".join(
            [
                "@echo off",
                f'set "OPENSCADPATH={libpath}"',
                f'start "" "{openscad}" "{assembly.resolve()}"',
                "",
            ]
        ),
        encoding="utf-8",
    )

    ps1 = output_dir / "open_assembly.ps1"
    ps1.write_text(
        "\n".join(
            [
                f'$env:OPENSCADPATH = "{libpath}"',
                f'& "{openscad}" "{assembly.resolve()}"',
                "",
            ]
        ),
        encoding="utf-8",
    )

    return [bat, ps1]
