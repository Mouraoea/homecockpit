"""Warn when build artifacts are out of date vs module YAML."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cockpit_mechanical.convert.module import module_source_fingerprint
from cockpit_mechanical.yaml_registry import load_module_definition


def warn_if_build_spec_stale(build_spec: dict[str, Any], output_dir: Path) -> bool:
    """Print a warning if module YAML differs from build_spec.json.

    Returns True if stale.
    """
    module_id = build_spec.get("module_id")
    if not module_id:
        return False

    try:
        definition = load_module_definition(module_id)
    except (KeyError, FileNotFoundError, ValueError):
        return False

    current = module_source_fingerprint(definition)
    stored = build_spec.get("source_fingerprint")
    if stored == current:
        return False

    convert_cmd = (
        f"cockpit-mechanical-convert --module {module_id} --output {output_dir}"
    )
    print(
        "WARNING: build_spec.json is stale (module YAML changed since last convert).\n"
        f"  Re-convert before rendering:\n  {convert_cmd}",
        file=__import__("sys").stderr,
    )
    return True
