"""Load module YAML definitions and produce HomeRacker build specs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from cockpit_mechanical.panels import CORNER_CUTOUT, PANEL_DEPTH_MM, build_panels
from cockpit_mechanical.frame import Dimensions, build_box_frame
from cockpit_mechanical.paths import PANELS_DIR, MODULES_DIR
from cockpit_mechanical.settings import MechanicalSettings, load_settings
from cockpit_mechanical.yaml_registry import load_module_definition


def _source_fingerprint(definition: dict[str, Any]) -> str:
    payload = json.dumps(
        {"dimensions": definition.get("dimensions"), "panels": definition.get("panels")},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def module_to_build_spec(
    module_id: str,
    modules_dir: Path | None = None,
    *,
    panels_dir: Path | None = None,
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
    panel_instances, panel_parts = build_panels(
        definition.get("panels", {}),
        dimensions,
        panels_dir or PANELS_DIR,
    )

    return {
        "schema_version": "1",
        "module_id": module_id,
        "description": definition.get("description", ""),
        "dimensions": frame["dimensions"],
        "dimensions_mm": frame["dimensions_mm"],
        "panels": definition.get("panels", {}),
        "panel_depth_mm": PANEL_DEPTH_MM,
        "panel_corner_cutout": CORNER_CUTOUT,
        "connector_policy": settings.connector_policy,
        "print_limit_units": settings.print_limit_units,
        "source_fingerprint": _source_fingerprint(definition),
        "side_topology": frame["side_topology"],
        "splits": frame["splits"],
        "parts": frame["parts"] + panel_parts,
        "instances": frame["instances"] + panel_instances,
        "lockpin_total": frame["lockpin_total"],
        "assembly_preview": settings.assembly_preview,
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
