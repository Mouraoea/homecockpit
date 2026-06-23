"""Load module YAML definitions and produce HomeRacker build specs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from hr_frame import Dimensions, build_box_frame

MECHANICAL_ROOT = Path(__file__).resolve().parent.parent
MODULES_DIR = MECHANICAL_ROOT / "modules"


def load_module_map(modules_dir: Path | None = None) -> dict[str, Any]:
    root = modules_dir or MODULES_DIR
    map_path = root / "module_map.yaml"
    with map_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_module_definition(module_id: str, modules_dir: Path | None = None) -> dict[str, Any]:
    root = modules_dir or MODULES_DIR
    module_map = load_module_map(root)
    modules = module_map.get("modules", {})
    if module_id not in modules:
        raise KeyError(f"Unknown module '{module_id}'. Known: {', '.join(sorted(modules))}")

    entry = modules[module_id]
    module_path = root / entry["file"]
    with module_path.open(encoding="utf-8") as handle:
        definition = yaml.safe_load(handle)

    if definition.get("id") and definition["id"] != module_id:
        raise ValueError(f"Module id mismatch: map={module_id}, file={definition['id']}")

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

    return {
        "schema_version": "1",
        "module_id": module_id,
        "description": definition.get("description", ""),
        "dimensions": frame["dimensions"],
        "dimensions_mm": frame["dimensions_mm"],
        "faces": definition.get("faces", {}),
        "connector_policy": load_module_map(modules_dir).get("connector_policy", {}),
        "face_topology": frame["face_topology"],
        "parts": frame["parts"],
        "instances": frame["instances"],
        "lockpin_total": frame["lockpin_total"],
    }


def write_build_spec(build_spec: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "build_spec.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(build_spec, handle, indent=2)
        handle.write("\n")
    return path
