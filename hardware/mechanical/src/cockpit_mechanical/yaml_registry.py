"""Unified YAML discovery and loading for modules and panel specs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from cockpit_mechanical.paths import COMPONENTS_DIR, PANELS_DIR, MODULES_DIR

SETTINGS_FILENAME = "settings.yaml"


def _discover_yaml_files(
    root: Path,
    *,
    skip_names: frozenset[str] = frozenset(),
    id_field: str = "id",
) -> dict[str, Path]:
    if not root.is_dir():
        raise FileNotFoundError(f"Directory not found: {root}")

    discovered: dict[str, Path] = {}
    for path in sorted(root.glob("*.yaml")):
        if path.name in skip_names:
            continue
        with path.open(encoding="utf-8") as handle:
            definition = yaml.safe_load(handle) or {}
        entity_id = definition.get(id_field)
        if not entity_id:
            raise ValueError(f"File {path.name} is missing required field '{id_field}'")
        entity_id = str(entity_id)
        if entity_id in discovered:
            raise ValueError(
                f"Duplicate id '{entity_id}' in {path.name} and {discovered[entity_id].name}"
            )
        discovered[entity_id] = path
    return discovered


def discover_module_files(modules_dir: Path | None = None) -> dict[str, Path]:
    root = modules_dir or MODULES_DIR
    return _discover_yaml_files(root, skip_names=frozenset({SETTINGS_FILENAME}))


def list_known_modules(modules_dir: Path | None = None) -> list[str]:
    return sorted(discover_module_files(modules_dir))


def load_module_definition(module_id: str, modules_dir: Path | None = None) -> dict[str, Any]:
    root = modules_dir or MODULES_DIR
    modules = discover_module_files(root)
    if module_id not in modules:
        raise KeyError(f"Unknown module '{module_id}'. Known: {', '.join(sorted(modules))}")

    module_path = modules[module_id]
    with module_path.open(encoding="utf-8") as handle:
        definition = yaml.safe_load(handle)

    if definition.get("id") != module_id:
        raise ValueError(f"Module id mismatch: requested={module_id}, file={definition.get('id')}")

    return definition


def discover_panel_specs(panels_dir: Path | None = None) -> dict[str, Path]:
    return _discover_yaml_files(panels_dir or PANELS_DIR)


def list_known_panel_specs(panels_dir: Path | None = None) -> list[str]:
    return sorted(discover_panel_specs(panels_dir))


def load_panel_definition(panel_id: str, panels_dir: Path | None = None) -> dict[str, Any]:
    root = panels_dir or PANELS_DIR
    specs = discover_panel_specs(root)
    if panel_id not in specs:
        raise KeyError(f"Unknown panel spec '{panel_id}'. Known: {', '.join(sorted(specs))}")

    spec_path = specs[panel_id]
    with spec_path.open(encoding="utf-8") as handle:
        definition = yaml.safe_load(handle)

    if definition.get("id") != panel_id:
        raise ValueError(f"Panel id mismatch: requested={panel_id}, file={definition.get('id')}")

    return definition


def load_panel_definition_from_path(path: Path) -> dict[str, Any]:
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Panel spec not found: {path}")

    with path.open(encoding="utf-8") as handle:
        definition = yaml.safe_load(handle) or {}

    panel_id = definition.get("id")
    if not panel_id:
        raise ValueError(f"Panel file {path.name} is missing required field 'id'")

    return definition


def discover_component_specs(components_dir: Path | None = None) -> dict[str, Path]:
    return _discover_yaml_files(components_dir or COMPONENTS_DIR)


def list_known_components(components_dir: Path | None = None) -> list[str]:
    return sorted(discover_component_specs(components_dir))


def load_component_definition(
    component_id: str,
    components_dir: Path | None = None,
) -> dict[str, Any]:
    root = components_dir or COMPONENTS_DIR
    specs = discover_component_specs(root)
    if component_id not in specs:
        raise KeyError(
            f"Unknown component '{component_id}'. Known: {', '.join(sorted(specs))}"
        )

    spec_path = specs[component_id]
    with spec_path.open(encoding="utf-8") as handle:
        definition = yaml.safe_load(handle)

    if definition.get("id") != component_id:
        raise ValueError(
            f"Component id mismatch: requested={component_id}, file={definition.get('id')}"
        )

    if "geometry" not in definition:
        raise ValueError(f"Component '{component_id}' is missing required field 'geometry'")

    return definition
