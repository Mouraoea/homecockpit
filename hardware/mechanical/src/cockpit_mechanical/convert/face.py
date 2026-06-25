"""Face segment YAML conversion helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cockpit_mechanical.faces import build_face_segment
from cockpit_mechanical.yaml_registry import (
    load_face_definition,
    load_face_definition_from_path,
)


def face_segment_to_spec(definition: dict[str, Any]) -> dict[str, Any]:
    return build_face_segment(definition)


def face_id_to_spec(face_id: str, faces_dir: Path | None = None) -> dict[str, Any]:
    definition = load_face_definition(face_id, faces_dir)
    return face_segment_to_spec(definition)


def write_face_spec(face_spec: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "face_spec.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(face_spec, handle, indent=2)
        handle.write("\n")
    return path


__all__ = [
    "face_id_to_spec",
    "face_segment_to_spec",
    "load_face_definition",
    "load_face_definition_from_path",
    "write_face_spec",
]
