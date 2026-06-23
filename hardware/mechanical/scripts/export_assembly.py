#!/usr/bin/env python3
"""Export manifest.json for 3D preview from generated artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def build_manifest(bom: dict, build_spec: dict, output_dir: Path) -> dict:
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Write manifest.json for STL viewer.")
    parser.add_argument("--input", required=True, type=Path, help="Directory with build artifacts")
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
    bom_path = input_dir / "bom.json"
    for path in (spec_path, bom_path):
        if not path.is_file():
            print(f"Missing {path}", file=sys.stderr)
            return 1

    with spec_path.open(encoding="utf-8") as handle:
        build_spec = json.load(handle)
    with bom_path.open(encoding="utf-8") as handle:
        bom = json.load(handle)

    manifest = build_manifest(bom, build_spec, output_dir)
    manifest_path = output_dir / "manifest.json"
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")

    print(f"Wrote {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
