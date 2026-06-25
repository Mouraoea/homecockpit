"""Export manifest.json for 3D preview from generated artifacts."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def build_manifest(bom: dict[str, Any], build_spec: dict[str, Any], output_dir: Path) -> dict[str, Any]:
    assembly = output_dir / "assembly.stl"
    if not assembly.is_file() or assembly.stat().st_size == 0:
        raise FileNotFoundError(f"Missing or empty assembly STL: {assembly}")

    parts = []
    for part in bom["parts"]:
        stl_rel = part["stl"]
        stl_path = output_dir / stl_rel
        parts.append(
            {
                "part_id": part["part_id"],
                "stl": stl_rel,
                "quantity": part["quantity"],
                "material_class": part["material_class"],
                "exists": stl_path.is_file() and stl_path.stat().st_size > 0,
            }
        )

    return {
        "schema_version": "1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "preset": build_spec["module_id"],
        "parameters": build_spec["dimensions"],
        "dimensions_mm": build_spec["dimensions_mm"],
        "parts": parts,
        "assembly": "assembly.stl",
        "lockpin_total": bom.get("lockpin_total", 0),
        "requirement_refs": ["REQ-MCH-GEN-030", "REQ-MCH-VIEW-004"],
    }


def write_manifest(bom: dict[str, Any], build_spec: dict[str, Any], output_dir: Path) -> Path:
    manifest = build_manifest(bom, build_spec, output_dir)
    manifest_path = output_dir / "manifest.json"
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")
    return manifest_path
