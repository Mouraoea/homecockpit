"""Shared full-pipeline orchestration for mechanical module builds."""

from __future__ import annotations

import json
from pathlib import Path

from cockpit_mechanical.bom import write_bom_artifacts
from cockpit_mechanical.convert import filter_build_spec_panels_only, module_to_build_spec, write_build_spec
from cockpit_mechanical.panels import PanelHeightBudgetExceeded
from cockpit_mechanical.manifest import write_manifest
from cockpit_mechanical.openscad import emit_openscad_launchers
from cockpit_mechanical.paths import MECHANICAL_ROOT, default_build_dir
from cockpit_mechanical.render import render_assembly, render_parts
from cockpit_mechanical.scad import emit_assembly_scad
from cockpit_mechanical.yaml_registry import list_known_modules, load_module_definition


def validate_module_id(module_id: str) -> None:
    load_module_definition(module_id)


def run_convert(
    module_id: str,
    output_dir: Path,
    modules_dir: Path | None = None,
    *,
    panels_only: list[str] | None = None,
) -> None:
    build_spec = module_to_build_spec(module_id, modules_dir)
    if panels_only:
        build_spec = filter_build_spec_panels_only(build_spec, panels_only)
    write_build_spec(build_spec, output_dir)
    emit_assembly_scad(build_spec, output_dir, MECHANICAL_ROOT)
    emit_openscad_launchers(output_dir)


def run_render(input_dir: Path, output_dir: Path, *, skip_assembly: bool = False) -> None:
    spec_path = input_dir / "build_spec.json"
    with spec_path.open(encoding="utf-8") as handle:
        build_spec = json.load(handle)
    if not skip_assembly:
        render_assembly(input_dir, output_dir)
    print("Rendering printable parts ...")
    render_parts(build_spec, output_dir, MECHANICAL_ROOT)


def run_bom(input_dir: Path, output_dir: Path) -> None:
    spec_path = input_dir / "build_spec.json"
    with spec_path.open(encoding="utf-8") as handle:
        build_spec = json.load(handle)
    write_bom_artifacts(build_spec, output_dir)


def run_manifest(input_dir: Path, output_dir: Path) -> None:
    spec_path = input_dir / "build_spec.json"
    bom_path = input_dir / "bom.json"
    with spec_path.open(encoding="utf-8") as handle:
        build_spec = json.load(handle)
    with bom_path.open(encoding="utf-8") as handle:
        bom = json.load(handle)
    write_manifest(bom, build_spec, output_dir)


def run_build_pipeline(
    module_id: str,
    output_dir: Path,
    *,
    skip_render: bool = False,
    panels_only: list[str] | None = None,
    modules_dir: Path | None = None,
) -> int:
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    panels_only_mode = panels_only is not None

    try:
        label = f"{module_id} (panels: {', '.join(panels_only)})" if panels_only else module_id
        print(f"\n>> convert {label}")
        run_convert(module_id, output_dir, modules_dir, panels_only=panels_only)
    except PanelHeightBudgetExceeded as exc:
        print(f"WARNING: {exc}", file=__import__("sys").stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR: {exc}", file=__import__("sys").stderr)
        return 1

    spec_path = output_dir / "build_spec.json"
    with spec_path.open(encoding="utf-8") as handle:
        build_spec = json.load(handle)
    if panels_only_mode and not build_spec.get("parts"):
        print(
            f"WARNING: no panel parts found for side(s): {', '.join(panels_only or [])}",
            file=__import__("sys").stderr,
        )

    if skip_render:
        print("\n>> build BOM")
        run_bom(output_dir, output_dir)
    else:
        print("\n>> render")
        run_render(output_dir, output_dir, skip_assembly=panels_only_mode)
        print("\n>> build BOM")
        run_bom(output_dir, output_dir)
        if not panels_only_mode:
            print("\n>> export manifest")
            run_manifest(output_dir, output_dir)

    print(f"\nDone. Output: {output_dir}")
    print("  build_spec.json  - topology and splits")
    print("  assembly.scad    - OpenSCAD preview (use open_assembly.bat)")
    if not skip_render:
        if not panels_only_mode:
            print("  assembly.stl     - 3D preview mesh")
        print("  parts/*.stl      - printable parts")
        print("  bom.json / bom.csv")
        if not panels_only_mode:
            print("  manifest.json")
    return 0


__all__ = [
    "default_build_dir",
    "list_known_modules",
    "run_bom",
    "run_build_pipeline",
    "run_convert",
    "run_manifest",
    "run_render",
    "validate_module_id",
]
