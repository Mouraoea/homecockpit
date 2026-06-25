"""Build BOM artifacts from build_spec.json."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cockpit_mechanical.parts.registry import handler_for


def build_bom(build_spec: dict[str, Any]) -> dict[str, Any]:
    parts = []
    for part in build_spec["parts"]:
        sku = part["sku"]
        entry: dict[str, Any] = {
            "part_id": sku,
            "quantity": part["quantity"],
            "stl": f"parts/{sku}.stl",
            "material_class": "v1_print",
        }
        handler = handler_for(part["type"])
        if handler.bom_entry_extras:
            entry.update(handler.bom_entry_extras(part))
        parts.append(entry)

    return {
        "schema_version": "1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "module_id": build_spec["module_id"],
        "description": build_spec.get("description", ""),
        "dimensions_mm": build_spec["dimensions_mm"],
        "parts": parts,
        "assembly_stl": "assembly.stl",
        "lockpin_total": build_spec.get("lockpin_total", 0),
    }


def write_bom_csv(bom: dict[str, Any], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["part_id", "quantity", "stl", "material_class", "notes"])
        for part in bom["parts"]:
            writer.writerow(
                [
                    part["part_id"],
                    part["quantity"],
                    part["stl"],
                    part["material_class"],
                    part.get("notes", ""),
                ]
            )


def write_bom_artifacts(build_spec: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    bom = build_bom(build_spec)
    bom_json = output_dir / "bom.json"
    bom_csv = output_dir / "bom.csv"
    with bom_json.open("w", encoding="utf-8") as handle:
        json.dump(bom, handle, indent=2)
        handle.write("\n")
    write_bom_csv(bom, bom_csv)
    return bom_json, bom_csv
