"""Load module YAML definitions and produce HomeRacker build specs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from cockpit_mechanical.faces import CORNER_CUTOUT, FACE_DEPTH_MM, build_faces
from cockpit_mechanical.frame import Dimensions, build_box_frame
from cockpit_mechanical.paths import FACES_DIR, MODULES_DIR
from cockpit_mechanical.settings import MechanicalSettings, load_settings
from cockpit_mechanical.yaml_registry import load_module_definition


def _source_fingerprint(definition: dict[str, Any]) -> str:
    payload = json.dumps(
        {"dimensions": definition.get("dimensions"), "faces": definition.get("faces")},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def module_to_build_spec(
    module_id: str,
    modules_dir: Path | None = None,
    *,
    faces_dir: Path | None = None,
) -> dict[str, Any]:
    definition = load_module_definition(module_id, modules_dir)
    settings = load_settings(modules_dir)
    dims = definition["dimensions"]
    dimensions = Dimensions(
        width=int(dims["width"]),
        depth=int(dims["depth"]),
        height=int(dims["height"]),
    )
    frame = build_box_frame(dimensions, settings)
    face_instances, face_parts = build_faces(
        definition.get("faces", {}),
        dimensions,
        faces_dir or FACES_DIR,
    )

    return {
        "schema_version": "1",
        "module_id": module_id,
        "description": definition.get("description", ""),
        "dimensions": frame["dimensions"],
        "dimensions_mm": frame["dimensions_mm"],
        "faces": definition.get("faces", {}),
        "face_depth_mm": FACE_DEPTH_MM,
        "face_corner_cutout": CORNER_CUTOUT,
        "connector_policy": settings.connector_policy,
        "print_limit_units": settings.print_limit_units,
        "source_fingerprint": _source_fingerprint(definition),
        "face_topology": frame["face_topology"],
        "splits": frame["splits"],
        "parts": frame["parts"] + face_parts,
        "instances": frame["instances"] + face_instances,
        "lockpin_total": frame["lockpin_total"],
    }


def module_source_fingerprint(definition: dict[str, Any]) -> str:
    return _source_fingerprint(definition)


def write_build_spec(build_spec: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "build_spec.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(build_spec, handle, indent=2)
        handle.write("\n")
    return path
