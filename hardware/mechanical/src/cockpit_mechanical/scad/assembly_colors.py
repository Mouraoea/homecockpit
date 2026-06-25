"""Assembly preview color helpers for OpenSCAD."""

from __future__ import annotations

from typing import Any

from cockpit_mechanical.panels.constants import SideName

DEFAULT_PANEL_COLOR = "DodgerBlue"
DEFAULT_FRAME_COLOR = "lightgray"

DEFAULT_PANEL_SIDE_COLORS: dict[SideName, str] = {
    "front": "DodgerBlue",
    "back": "RoyalBlue",
    "left": "SteelBlue",
    "right": "CornflowerBlue",
    "top": "Navy",
    "bottom": "LightSteelBlue",
}

FRAME_PART_TYPES = frozenset({"connector", "support", "lockpin"})


def normalize_preview_settings(raw: dict[str, Any] | None) -> dict[str, Any]:
    if not raw:
        return {"enabled": True, "panel_color": DEFAULT_PANEL_COLOR, "frame_color": DEFAULT_FRAME_COLOR}

    enabled = bool(raw.get("enabled", True))
    panel_color = str(raw.get("panel_color", DEFAULT_PANEL_COLOR))
    frame_color = str(raw.get("frame_color", DEFAULT_FRAME_COLOR))
    by_side = dict(raw.get("panels_by_side") or {})

    return {
        "enabled": enabled,
        "panel_color": panel_color,
        "frame_color": frame_color,
        "panels_by_side": by_side,
    }


def preview_color_for_instance(
    inst: dict[str, Any],
    preview_settings: dict[str, Any] | None,
) -> str | None:
    settings = normalize_preview_settings(preview_settings)
    if not settings["enabled"]:
        return None

    type_name = inst.get("type")
    if type_name == "panel":
        side = inst.get("side")
        by_side = settings.get("panels_by_side") or {}
        if side and side in by_side:
            return str(by_side[side])
        return str(settings["panel_color"])

    if type_name in FRAME_PART_TYPES:
        return str(settings["frame_color"])

    return None
