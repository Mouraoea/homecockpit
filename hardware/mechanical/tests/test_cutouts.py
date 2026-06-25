"""Tests for panel component cutouts."""

from __future__ import annotations

import unittest
from pathlib import Path

from cockpit_mechanical.frame import Dimensions
from cockpit_mechanical.panels import build_panels
from cockpit_mechanical.panels.cutouts import (
    holes_for_full_blank_render,
    holes_openscad_literal,
    resolve_component_holes,
    segment_v_center_mm,
)
from cockpit_mechanical.parts.registry import panel_scad_body, panel_stl_defines
from cockpit_mechanical.parts.context import PartContext
from cockpit_mechanical.yaml_registry import load_component_definition

COMPONENTS_DIR = Path(__file__).resolve().parent.parent / "components"
PANELS_DIR = Path(__file__).resolve().parent.parent / "panels"


class TestComponentDefinitions(unittest.TestCase):
    def test_load_potentiometer(self) -> None:
        component = load_component_definition("potentiometer", COMPONENTS_DIR)
        self.assertEqual(component["geometry"]["type"], "circle")
        self.assertEqual(component["geometry"]["radius_mm"], 10)


class TestCutoutResolution(unittest.TestCase):
    def test_top_left_to_centered_coords(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [75, 37.5]}],
        }
        holes = resolve_component_holes(
            panel_def,
            width_mm=150,
            height_mm=75,
            thin_axis="z",
            components_dir=COMPONENTS_DIR,
        )
        self.assertEqual(len(holes), 1)
        self.assertEqual(holes[0]["a"], 0.0)
        self.assertEqual(holes[0]["b"], 0.0)
        self.assertEqual(holes[0]["radius_mm"], 10)

    def test_hole_outside_panel_raises(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [5, 5]}],
        }
        with self.assertRaises(ValueError):
            resolve_component_holes(
                panel_def,
                width_mm=150,
                height_mm=75,
                thin_axis="z",
                components_dir=COMPONENTS_DIR,
            )

    def test_segment_offset_maps_to_full_blank(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [75, 37.5]}],
        }
        holes = resolve_component_holes(
            panel_def,
            width_mm=150,
            height_mm=75,
            thin_axis="z",
            components_dir=COMPONENTS_DIR,
        )
        center_v = segment_v_center_mm(
            v_offset_units=0,
            seg_span_v_units=5,
            full_span_v_units=16,
        )
        self.assertEqual(center_v, -82.5)
        shifted = holes_for_full_blank_render(
            holes,
            clip_segment=True,
            v_offset_units=0,
            seg_span_v_units=5,
            full_span_v_units=16,
        )
        self.assertEqual(shifted[0]["b"], -82.5)

    def test_openscad_literal(self) -> None:
        holes = [{"a": 0, "b": -10, "radius_mm": 10}]
        self.assertEqual(holes_openscad_literal(holes), "[[0,-10,10]]")
        self.assertEqual(holes_openscad_literal([]), "[]")


class TestBuildPanelsWithComponents(unittest.TestCase):
    def test_panel_1_includes_component_holes(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        instances, parts = build_panels(
            {"top": {"panel": ["panel_1", "none"]}},
            dims,
            PANELS_DIR,
        )
        self.assertEqual(len(instances), 1)
        self.assertIn("component_holes", instances[0])
        self.assertEqual(len(instances[0]["component_holes"]), 1)
        self.assertEqual(parts[0]["component_holes"][0]["component_id"], "potentiometer")

    def test_scad_emit_includes_holes(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        instances, _ = build_panels(
            {"top": {"panel": ["panel_1", "none"]}},
            dims,
            PANELS_DIR,
        )
        ctx = PartContext(
            mechanical_root=Path(__file__).resolve().parent.parent,
            build_spec={},
        )
        body = panel_scad_body(instances[0], ctx)
        self.assertIn("holes=[[0,-82.5,10]]", body)

    def test_stl_defines_include_holes(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        _, parts = build_panels(
            {"top": {"panel": ["panel_1", "none"]}},
            dims,
            PANELS_DIR,
        )
        ctx = PartContext(
            mechanical_root=Path(__file__).resolve().parent.parent,
            build_spec={},
        )
        defines = panel_stl_defines(parts[0], ctx)
        self.assertEqual(defines["holes"], "[[0,-82.5,10]]")


if __name__ == "__main__":
    unittest.main()
