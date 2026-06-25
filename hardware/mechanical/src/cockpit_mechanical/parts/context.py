"""Shared context for part-type handlers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PartContext:
    mechanical_root: Path
    build_spec: dict[str, Any]
    output_dir: Path | None = None

    def homeracker_core_parts(self) -> Path:
        return self.mechanical_root / "vendor" / "homeracker" / "models" / "core" / "parts"

    def face_blank_scad(self) -> Path:
        return self.mechanical_root / "scad" / "face_blank.scad"

    def face_segment_scad(self) -> Path:
        return self.mechanical_root / "scad" / "face_segment.scad"

    def face_corner_cutout_defaults(self) -> dict[str, Any]:
        return self.build_spec.get("face_corner_cutout", {})
