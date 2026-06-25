"""Tests for debug coordinate frame emission."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cockpit_mechanical.convert import module_to_build_spec
from cockpit_mechanical.paths import MECHANICAL_ROOT
from cockpit_mechanical.scad import emit_assembly_scad
from cockpit_mechanical.scad.debug_coords_emit import (
    debug_frames_for_panel,
    world_position_for_panel_uv,
)


class TestDebugCoordsEmit(unittest.TestCase):
    def test_world_position_for_panel_origin_top(self) -> None:
        inst = {
            "side": "top",
            "thin_axis": "z",
            "span_units": [10, 16],
            "full_span_v_units": 16,
            "v_offset_units": 0,
            "seg_span_v_units": 7,
            "position": [75.0, 120.0, 121.05],
        }
        pos = world_position_for_panel_uv(inst, 0.0, 0.0)
        self.assertEqual(pos[0], 0.0)
        self.assertEqual(pos[1], 240.0)

    def test_debug_frames_include_component(self) -> None:
        inst = {
            "id": "panel_top_panel_1_0",
            "side": "top",
            "thin_axis": "z",
            "span_units": [10, 16],
            "full_span_v_units": 16,
            "v_offset_units": 0,
            "component_holes": [
                {
                    "kind": "circle",
                    "component_id": "potentiometer",
                    "at_mm": [20.0, 10.0],
                }
            ],
            "position": [75.0, 120.0, 121.05],
        }
        frames = debug_frames_for_panel(inst)
        labels = [frame["label"] for frame in frames]
        self.assertIn("panel_top_panel_1_0_origin", labels)
        self.assertIn("panel_top_panel_1_0_potentiometer", labels)

    def test_assembly_scad_includes_debug_when_enabled(self) -> None:
        spec = module_to_build_spec("module_prototyping")
        spec = {
            **spec,
            "assembly_preview": {
                **spec.get("assembly_preview", {}),
                "debug_coords": {"enabled": True, "axis_length_mm": 12},
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = emit_assembly_scad(spec, Path(tmp), MECHANICAL_ROOT)
            content = path.read_text(encoding="utf-8")
            self.assertIn("debug_panel_uv_frame(", content)
            self.assertIn('side="top"', content)
            self.assertIn("debug frame:", content)


if __name__ == "__main__":
    unittest.main()
