"""Warn when build artifacts are out of date vs module YAML."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

MECHANICAL_ROOT = Path(__file__).resolve().parent.parent


def warn_if_build_spec_stale(build_spec: dict[str, Any], output_dir: Path) -> bool:
    """Print a warning if module YAML dimensions differ from build_spec.json.

    Returns True if stale.
    """
    module_id = build_spec.get("module_id")
    if not module_id:
        return False

    sys.path.insert(0, str(MECHANICAL_ROOT / "lib"))
    try:
        from hr_convert import load_module_definition  # noqa: WPS433

        definition = load_module_definition(module_id)
    except (KeyError, FileNotFoundError, ValueError):
        return False

    yaml_dims = definition.get("dimensions", {})
    spec_dims = build_spec.get("dimensions", {})
    if yaml_dims == spec_dims:
        return False

    convert_cmd = (
        f"python {MECHANICAL_ROOT / 'scripts' / 'convert_module.py'} "
        f"--module {module_id} --output {output_dir}"
    )
    print(
        f"WARNING: build_spec.json is stale (YAML {yaml_dims} != spec {spec_dims}).\n"
        f"  Re-convert before rendering:\n  {convert_cmd}",
        file=sys.stderr,
    )
    return True
