#!/usr/bin/env python3
"""Build BOM artifacts from build_spec.json."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent.parent / "lib"
sys.path.insert(0, str(LIB_DIR))

from stale_build_check import warn_if_build_spec_stale  # noqa: E402


def build_bom(build_spec: dict) -> dict:
    parts = []
    for part in build_spec["parts"]:
        sku = part["sku"]
        entry = {
            "part_id": sku,
            "quantity": part["quantity"],
            "stl": f"parts/{sku}.stl",
            "material_class": "v1_print",
        }
        if part["type"] == "connector":
            entry["notes"] = "Print with optimal_orientation=true"
        elif part["type"] == "lockpin":
            entry["notes"] = "Print multiple; consider MakerWorld 100-pin plate"
        elif part["type"] == "face":
            entry["notes"] = (
                f"Blank face {part['span_width_units']}x{part['span_height_units']} HR units; "
                f"depth {part['depth_mm']} mm"
            )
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


def write_bom_csv(bom: dict, path: Path) -> None:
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate BOM from build_spec.json.")
    parser.add_argument("--input", required=True, type=Path, help="Directory with build_spec.json")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output directory (defaults to --input)",
    )
    args = parser.parse_args()

    input_dir = args.input.resolve()
    output_dir = (args.output or args.input).resolve()
    spec_path = input_dir / "build_spec.json"
    if not spec_path.is_file():
        print(f"Missing {spec_path}", file=sys.stderr)
        return 1

    with spec_path.open(encoding="utf-8") as handle:
        build_spec = json.load(handle)

    warn_if_build_spec_stale(build_spec, input_dir)

    bom = build_bom(build_spec)
    bom_json = output_dir / "bom.json"
    bom_csv = output_dir / "bom.csv"

    with bom_json.open("w", encoding="utf-8") as handle:
        json.dump(bom, handle, indent=2)
        handle.write("\n")
    write_bom_csv(bom, bom_csv)

    print(f"Wrote {bom_json.name} and {bom_csv.name} to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
