from cockpit_mechanical.faces.constants import (
    CONNECTOR_OUTER_MM,
    CORNER_CUTOUT,
    CORNER_CUT_SIDE_MM,
    CORNER_CUT_WIDTH_MM,
    FACE_DEPTH_MM,
    FACE_SPANS,
    FaceName,
    ThinAxis,
)
from cockpit_mechanical.faces.exceptions import FaceHeightBudgetExceeded
from cockpit_mechanical.faces.geometry import (
    face_blank_size_mm,
    face_geometry,
    face_segment_sku,
    lockpin_hole_count,
)
from cockpit_mechanical.faces.module_faces import build_faces
from cockpit_mechanical.faces.panel_dsl import PanelSlot, parse_panel_slot, resolve_panel_stack
from cockpit_mechanical.faces.segment_builder import build_face_segment, validate_face_segment

__all__ = [
    "CONNECTOR_OUTER_MM",
    "CORNER_CUTOUT",
    "CORNER_CUT_SIDE_MM",
    "CORNER_CUT_WIDTH_MM",
    "FACE_DEPTH_MM",
    "FACE_SPANS",
    "FaceHeightBudgetExceeded",
    "FaceName",
    "PanelSlot",
    "ThinAxis",
    "build_face_segment",
    "build_faces",
    "face_blank_size_mm",
    "face_geometry",
    "face_segment_sku",
    "lockpin_hole_count",
    "parse_panel_slot",
    "resolve_panel_stack",
    "validate_face_segment",
]
