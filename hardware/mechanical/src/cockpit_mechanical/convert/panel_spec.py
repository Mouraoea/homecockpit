"""Panel segment YAML conversion helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cockpit_mechanical.panels import build_panel_segment
from cockpit_mechanical.yaml_registry import (
    load_panel_definition,
    load_panel_definition_from_path,
)


def panel_segment_to_spec(definition: dict[str, Any]) -> dict[str, Any]:
    return build_panel_segment(definition)


def panel_id_to_spec(panel_id: str, panels_dir: Path | None = None) -> dict[str, Any]:
    definition = load_panel_definition(panel_id, panels_dir)
    return panel_segment_to_spec(definition)


def write_panel_spec(panel_spec: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "panel_spec.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(panel_spec, handle, indent=2)
        handle.write("\n")
    return path


__all__ = [
    "panel_id_to_spec",
    "panel_segment_to_spec",
    "load_panel_definition",
    "load_panel_definition_from_path",
    "write_panel_spec",
]
