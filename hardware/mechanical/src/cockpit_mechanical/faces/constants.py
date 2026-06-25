"""Face panel constants and type aliases."""

from __future__ import annotations

from typing import Literal

from cockpit_mechanical.frame import BASE_UNIT_MM

CONNECTOR_OUTER_MM = 19.2
FACE_DEPTH_MM = round((CONNECTOR_OUTER_MM - BASE_UNIT_MM) / 2, 3)
CORNER_CUT_SIDE_MM = 30.1
CORNER_CUT_WIDTH_MM = 17.2

CORNER_CUTOUT = {
    "side_mm": CORNER_CUT_SIDE_MM,
    "width_mm": CORNER_CUT_WIDTH_MM,
}

FaceName = Literal["front", "back", "left", "right", "top", "bottom"]
ThinAxis = Literal["x", "y", "z"]
MIN_FACE_SPAN_UNITS = 3
SlotKind = Literal["none", "blank", "panel"]

FACE_SPANS: dict[FaceName, tuple[str, str]] = {
    "front": ("width", "height"),
    "back": ("width", "height"),
    "left": ("depth", "height"),
    "right": ("depth", "height"),
    "top": ("width", "depth"),
    "bottom": ("width", "depth"),
}
