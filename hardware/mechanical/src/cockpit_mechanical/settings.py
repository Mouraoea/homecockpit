"""Shared mechanical generation settings from modules/settings.yaml."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from cockpit_mechanical.paths import MODULES_DIR

SETTINGS_FILENAME = "settings.yaml"


@dataclass(frozen=True)
class MechanicalSettings:
    print_limit_units: int = 16
    connector_policy: dict[str, str] = field(default_factory=dict)
    assembly_preview: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MechanicalSettings:
        return cls(
            print_limit_units=int(data.get("print_limit_units", 16)),
            connector_policy=dict(data.get("connector_policy") or {}),
            assembly_preview=dict(data.get("assembly_preview") or {}),
        )

    def splice_inline_sku(self) -> str:
        code = self.connector_policy.get("splice_inline", "1D2W")
        return f"HR-CONNECTOR-{code}"

    def assembly_3d_sku(self) -> str:
        code = self.connector_policy.get("assembly_3d", "3D3W")
        return f"HR-CONNECTOR-{code}"


def load_settings(modules_dir: Path | None = None) -> MechanicalSettings:
    root = modules_dir or MODULES_DIR
    settings_path = root / SETTINGS_FILENAME
    if not settings_path.is_file():
        raise FileNotFoundError(f"Missing module settings file: {settings_path}")
    with settings_path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return MechanicalSettings.from_dict(data)
