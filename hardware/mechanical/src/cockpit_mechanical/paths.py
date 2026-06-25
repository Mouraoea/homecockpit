"""Filesystem paths for the mechanical subsystem."""

from __future__ import annotations

from pathlib import Path

# hardware/mechanical/
MECHANICAL_ROOT = Path(__file__).resolve().parent.parent.parent

MODULES_DIR = MECHANICAL_ROOT / "modules"
COMPONENTS_DIR = MECHANICAL_ROOT / "components"
PANELS_DIR = MECHANICAL_ROOT / "panels"
SCAD_DIR = MECHANICAL_ROOT / "scad"
HOMERACKER_ROOT = MECHANICAL_ROOT / "vendor" / "homeracker"


def repo_root() -> Path:
    return MECHANICAL_ROOT.parent.parent


def default_build_dir(module_id: str) -> Path:
    return repo_root() / "build" / "mechanical" / module_id
