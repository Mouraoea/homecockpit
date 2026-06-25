"""Load module YAML definitions and produce HomeRacker build specs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from hr_faces import CORNER_CUTOUT, FACE_DEPTH_MM, build_faces
from hr_face_convert import FACES_DIR
from hr_frame import Dimensions, build_box_frame

MECHANICAL_ROOT = Path(__file__).resolve().parent.parent
MODULES_DIR = MECHANICAL_ROOT / "modules"
SETTINGS_FILENAME = "settings.yaml"


def load_settings(modules_dir: Path | None = None) -> dict[str, Any]:
    root = modules_dir or MODULES_DIR
    settings_path = root / SETTINGS_FILENAME
    if not settings_path.is_file():
        raise FileNotFoundError(f"Missing module settings file: {settings_path}")
    with settings_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def discover_module_files(modules_dir: Path | None = None) -> dict[str, Path]:
    """Scan modules_dir for module YAML files; return {module_id: path}."""
    root = modules_dir or MODULES_DIR
    if not root.is_dir():
        raise FileNotFoundError(f"Modules directory not found: {root}")

    discovered: dict[str, Path] = {}
    for path in sorted(root.glob("*.yaml")):
        if path.name == SETTINGS_FILENAME:
            continue
        with path.open(encoding="utf-8") as handle:
            definition = yaml.safe_load(handle) or {}
        module_id = definition.get("id")
        if not module_id:
            raise ValueError(f"Module file {path.name} is missing required field 'id'")
        if module_id in discovered:
            raise ValueError(
                f"Duplicate module id '{module_id}' in {path.name} and {discovered[module_id].name}"
            )
        discovered[str(module_id)] = path
    return discovered


def list_known_modules(modules_dir: Path | None = None) -> list[str]:
    return sorted(discover_module_files(modules_dir))


def load_module_definition(module_id: str, modules_dir: Path | None = None) -> dict[str, Any]:
    root = modules_dir or MODULES_DIR
    modules = discover_module_files(root)
    if module_id not in modules:
        raise KeyError(f"Unknown module '{module_id}'. Known: {', '.join(sorted(modules))}")

    module_path = modules[module_id]
    with module_path.open(encoding="utf-8") as handle:
        definition = yaml.safe_load(handle)

    if definition.get("id") != module_id:
        raise ValueError(f"Module id mismatch: requested={module_id}, file={definition.get('id')}")

    return definition


def module_to_build_spec(module_id: str, modules_dir: Path | None = None) -> dict[str, Any]:
    definition = load_module_definition(module_id, modules_dir)
    dims = definition["dimensions"]
    dimensions = Dimensions(
        width=int(dims["width"]),
        depth=int(dims["depth"]),
        height=int(dims["height"]),
    )
    frame = build_box_frame(dimensions)
    face_instances, face_parts = build_faces(
        definition.get("faces", {}), dimensions, FACES_DIR
    )
    settings = load_settings(modules_dir)

    return {
        "schema_version": "1",
        "module_id": module_id,
        "description": definition.get("description", ""),
        "dimensions": frame["dimensions"],
        "dimensions_mm": frame["dimensions_mm"],
        "faces": definition.get("faces", {}),
        "face_depth_mm": FACE_DEPTH_MM,
        "face_corner_cutout": CORNER_CUTOUT,
        "connector_policy": settings.get("connector_policy", {}),
        "face_topology": frame["face_topology"],
        "splits": frame["splits"],
        "parts": frame["parts"] + face_parts,
        "instances": frame["instances"] + face_instances,
        "lockpin_total": frame["lockpin_total"],
    }


def write_build_spec(build_spec: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "build_spec.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(build_spec, handle, indent=2)
        handle.write("\n")
    return path
