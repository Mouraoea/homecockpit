"""Resolve OpenSCAD executable and library paths for the vendored HomeRacker toolchain."""

from __future__ import annotations

import sys
from pathlib import Path

from cockpit_mechanical.paths import HOMERACKER_ROOT, MECHANICAL_ROOT

SCADM_PKG = HOMERACKER_ROOT / "cmd" / "scadm"


def homeracker_root() -> Path:
    if not (HOMERACKER_ROOT / "scadm.json").is_file():
        raise FileNotFoundError(f"HomeRacker vendor not found at {HOMERACKER_ROOT}")
    return HOMERACKER_ROOT


def ensure_scadm_on_path() -> None:
    pkg = str(SCADM_PKG)
    if pkg not in sys.path:
        sys.path.insert(0, pkg)


def libraries_dir() -> Path:
    ensure_scadm_on_path()
    from scadm.installer import get_install_paths  # noqa: WPS433

    _, libs = get_install_paths(homeracker_root())
    if not libs.is_dir():
        raise FileNotFoundError(
            f"OpenSCAD libraries not found at {libs}. "
            "Run: cd hardware/mechanical/vendor/homeracker && scadm install"
        )
    return libs


def find_openscad_exe() -> Path:
    ensure_scadm_on_path()
    from scadm.installer import find_openscad_exe, get_install_paths  # noqa: WPS433

    install_dir, _ = get_install_paths(homeracker_root())
    exe = find_openscad_exe(install_dir)
    if exe is None:
        raise RuntimeError(
            "OpenSCAD not installed. Run: cd hardware/mechanical/vendor/homeracker && scadm install"
        )
    return exe


def openscadpath_for_gui() -> str:
    return str(libraries_dir().resolve())


__all__ = [
    "MECHANICAL_ROOT",
    "find_openscad_exe",
    "homeracker_root",
    "libraries_dir",
    "openscadpath_for_gui",
]
