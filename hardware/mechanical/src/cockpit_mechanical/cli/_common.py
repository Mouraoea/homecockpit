"""Shared CLI helpers."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def load_build_spec(input_dir: Path) -> dict:
    spec_path = input_dir / "build_spec.json"
    if not spec_path.is_file():
        print(f"Missing {spec_path}", file=sys.stderr)
        raise SystemExit(1)
    with spec_path.open(encoding="utf-8") as handle:
        return json.load(handle)


def resolve_io_dirs(input_dir: Path, output_dir: Path | None) -> tuple[Path, Path]:
    resolved_input = input_dir.resolve()
    resolved_output = (output_dir or input_dir).resolve()
    return resolved_input, resolved_output
