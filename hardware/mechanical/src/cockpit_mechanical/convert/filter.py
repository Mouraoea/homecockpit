"""Filter build specs for partial builds (e.g. panel sides only)."""

from __future__ import annotations

from typing import Any

from cockpit_mechanical.panels.constants import SideName

PANEL_SIDES: frozenset[SideName] = frozenset(
    {"front", "back", "left", "right", "top", "bottom"}
)


def normalize_panel_sides(sides: list[str]) -> list[SideName]:
    normalized: list[SideName] = []
    for side in sides:
        key = side.lower()
        if key not in PANEL_SIDES:
            raise ValueError(
                f"Unknown panel side '{side}'. "
                f"Expected one of: {', '.join(sorted(PANEL_SIDES))}"
            )
        if key not in normalized:
            normalized.append(key)  # type: ignore[arg-type]
    return normalized


def _panel_instance_matches_part(inst: dict[str, Any], part: dict[str, Any]) -> bool:
    if inst.get("side") != part.get("side"):
        return False
    if inst.get("thin_axis") != part.get("thin_axis"):
        return False
    if inst.get("panel") != part.get("panel"):
        return False
    if inst["span_units"][0] != part.get("span_width_units"):
        return False
    if part.get("clip_segment"):
        return (
            inst.get("clip_segment")
            and inst.get("seg_span_v_units") == part.get("seg_span_v_units")
            and inst.get("v_offset_units") == part.get("v_offset_units")
            and inst.get("full_span_v_units") == part.get("full_span_v_units")
        )
    return (
        not part.get("clip_segment")
        and not inst.get("clip_segment")
        and inst["span_units"][1] == part.get("span_height_units")
    )


def filter_build_spec_panels_only(
    build_spec: dict[str, Any],
    sides: list[str],
) -> dict[str, Any]:
    """Return a copy of *build_spec* with only panel parts/instances on *sides*."""
    side_set = set(normalize_panel_sides(sides))
    filtered_instances = [
        inst
        for inst in build_spec["instances"]
        if inst["type"] == "panel" and inst.get("side") in side_set
    ]
    filtered_parts = [
        part
        for part in build_spec["parts"]
        if part["type"] == "panel"
        and any(_panel_instance_matches_part(inst, part) for inst in filtered_instances)
    ]

    return {
        **build_spec,
        "build_mode": "panels_only",
        "panels_only_sides": sorted(side_set),
        "instances": filtered_instances,
        "parts": filtered_parts,
        "lockpin_total": 0,
    }
