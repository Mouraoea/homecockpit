"""Load face segment YAML definitions and produce face specs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from hr_faces import build_face_segment

MECHANICAL_ROOT = Path(__file__).resolve().parent.parent
FACES_DIR = MECHANICAL_ROOT / "faces"


def discover_face_specs(faces_dir: Path | None = None) -> dict[str, Path]:
    """Scan faces_dir for face segment YAML files; return {id: path}."""
    root = faces_dir or FACES_DIR
    if not root.is_dir():
        raise FileNotFoundError(f"Faces directory not found: {root}")

    discovered: dict[str, Path] = {}
    for path in sorted(root.glob("*.yaml")):
        with path.open(encoding="utf-8") as handle:
            definition = yaml.safe_load(handle) or {}
        face_id = definition.get("id")
        if not face_id:
            raise ValueError(f"Face file {path.name} is missing required field 'id'")
        if face_id in discovered:
            raise ValueError(
                f"Duplicate face id '{face_id}' in {path.name} and {discovered[face_id].name}"
            )
        discovered[str(face_id)] = path
    return discovered


def list_known_face_specs(faces_dir: Path | None = None) -> list[str]:
    return sorted(discover_face_specs(faces_dir))


def load_face_segment_definition(
    face_id: str,
    faces_dir: Path | None = None,
) -> dict[str, Any]:
    root = faces_dir or FACES_DIR
    specs = discover_face_specs(root)
    if face_id not in specs:
        raise KeyError(f"Unknown face spec '{face_id}'. Known: {', '.join(sorted(specs))}")

    spec_path = specs[face_id]
    with spec_path.open(encoding="utf-8") as handle:
        definition = yaml.safe_load(handle)

    if definition.get("id") != face_id:
        raise ValueError(f"Face id mismatch: requested={face_id}, file={definition.get('id')}")

    return definition


def load_face_segment_from_path(path: Path) -> dict[str, Any]:
    """Load a face segment YAML file by path."""
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Face spec not found: {path}")

    with path.open(encoding="utf-8") as handle:
        definition = yaml.safe_load(handle) or {}

    face_id = definition.get("id")
    if not face_id:
        raise ValueError(f"Face file {path.name} is missing required field 'id'")

    return definition


def face_segment_to_spec(definition: dict[str, Any]) -> dict[str, Any]:
    return build_face_segment(definition)


def face_id_to_spec(face_id: str, faces_dir: Path | None = None) -> dict[str, Any]:
    definition = load_face_segment_definition(face_id, faces_dir)
    return face_segment_to_spec(definition)


def write_face_spec(face_spec: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "face_spec.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(face_spec, handle, indent=2)
        handle.write("\n")
    return path
