from cockpit_mechanical.panels.constants import (
    CONNECTOR_OUTER_MM,
    CORNER_CUTOUT,
    CORNER_CUT_SIDE_MM,
    CORNER_CUT_WIDTH_MM,
    PANEL_DEPTH_MM,
    SIDE_SPANS,
    SideName,
    ThinAxis,
)
from cockpit_mechanical.panels.exceptions import PanelHeightBudgetExceeded
from cockpit_mechanical.panels.geometry import (
    panel_blank_size_mm,
    side_panel_geometry,
    panel_segment_sku,
    lockpin_hole_count,
)
from cockpit_mechanical.panels.module_panels import build_panels
from cockpit_mechanical.panels.panel_dsl import PanelSlot, parse_panel_slot, resolve_panel_stack
from cockpit_mechanical.panels.segment_builder import build_panel_segment, validate_panel_segment

__all__ = [
    "CONNECTOR_OUTER_MM",
    "CORNER_CUTOUT",
    "CORNER_CUT_SIDE_MM",
    "CORNER_CUT_WIDTH_MM",
    "PANEL_DEPTH_MM",
    "SIDE_SPANS",
    "PanelHeightBudgetExceeded",
    "SideName",
    "PanelSlot",
    "ThinAxis",
    "build_panel_segment",
    "build_panels",
    "panel_blank_size_mm",
    "side_panel_geometry",
    "panel_segment_sku",
    "lockpin_hole_count",
    "parse_panel_slot",
    "resolve_panel_stack",
    "validate_panel_segment",
]
