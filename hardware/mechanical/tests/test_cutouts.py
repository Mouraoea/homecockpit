"""Tests for panel component cutouts."""

from __future__ import annotations

import unittest
from pathlib import Path

from cockpit_mechanical.frame import Dimensions
from cockpit_mechanical.panels import build_panels
from cockpit_mechanical.panels.cutouts import (
    _cutouts_from_component,
    circle_holes_openscad_literal,
    holes_for_full_blank_render,
    rect_holes_openscad_literal,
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
        self.assertEqual(component["geometry"]["radius_mm"], 5)
        mounts = component["geometry"]["mounts"]
        self.assertEqual(len(mounts), 1)
        mount = mounts[0]
        self.assertEqual(mount["type"], "rectangle")
        self.assertEqual(mount["width_mm"], 3)
        self.assertEqual(mount["height_mm"], 1.5)
        self.assertEqual(mount["offset_mm"], [0, 7.8])
        self.assertEqual(mount["rotation_at_component_deg"], -90)
        self.assertEqual(mount["rotation_at_cutout_deg"], 0)


class TestCutoutResolution(unittest.TestCase):
    def test_top_left_to_centered_coords(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [75, 37.5]}],
        }
        cutouts = resolve_component_holes(
            panel_def,
            width_mm=150,
            height_mm=75,
            thin_axis="z",
            components_dir=COMPONENTS_DIR,
        )
        self.assertEqual(len(cutouts), 2)
        circle = next(item for item in cutouts if item["kind"] == "circle")
        rect = next(item for item in cutouts if item["kind"] == "rectangle")
        self.assertEqual(circle["a"], 0.0)
        self.assertEqual(circle["b"], 0.0)
        self.assertEqual(circle["radius_mm"], 5)
        self.assertAlmostEqual(rect["a"], 7.8)
        self.assertAlmostEqual(rect["b"], 0.0)
        self.assertEqual(rect["width_mm"], 3)
        self.assertEqual(rect["height_mm"], 1.5)
        self.assertEqual(rect["angle_deg"], -90)

    def test_hole_outside_panel_raises(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [2, 2]}],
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
        cutouts = resolve_component_holes(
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
            cutouts,
            clip_segment=True,
            v_offset_units=0,
            seg_span_v_units=5,
            full_span_v_units=16,
        )
        circle = next(item for item in shifted if item["kind"] == "circle")
        rect = next(item for item in shifted if item["kind"] == "rectangle")
        self.assertEqual(circle["b"], -82.5)
        self.assertEqual(rect["b"], -82.5)

    def test_openscad_literals(self) -> None:
        circles = [{"kind": "circle", "a": 0, "b": -10, "radius_mm": 5}]
        rects = [
            {
                "kind": "rectangle",
                "a": 7.8,
                "b": -10,
                "width_mm": 3,
                "height_mm": 1.5,
                "angle_deg": -90,
            }
        ]
        self.assertEqual(circle_holes_openscad_literal(circles), "[[0,-10,5]]")
        self.assertEqual(rect_holes_openscad_literal(rects), "[[7.8,-10,3,1.5,-90]]")
        self.assertEqual(circle_holes_openscad_literal([]), "[]")
        self.assertEqual(rect_holes_openscad_literal([]), "[]")

    def test_multiple_mounts_with_split_rotations(self) -> None:
        component = {
            "id": "test_part",
            "geometry": {
                "type": "circle",
                "radius_mm": 5,
                "mounts": [
                    {
                        "type": "rectangle",
                        "width_mm": 4,
                        "height_mm": 2,
                        "offset_mm": [3, 0],
                        "rotation_at_component_deg": 0,
                        "rotation_at_cutout_deg": 45,
                    },
                    {
                        "type": "rectangle",
                        "width_mm": 2,
                        "height_mm": 1,
                        "offset_mm": [0, 6],
                        "rotation_at_component_deg": 90,
                        "rotation_at_cutout_deg": 0,
                    },
                ],
            },
        }
        cutouts = _cutouts_from_component(
            component,
            component_id="test_part",
            panel_id="panel",
            x_mm=75,
            y_mm=37.5,
            panel_width_mm=150,
            panel_height_mm=75,
        )
        rects = [item for item in cutouts if item["kind"] == "rectangle"]
        self.assertEqual(len(rects), 2)
        self.assertAlmostEqual(rects[0]["a"], 3.0)
        self.assertAlmostEqual(rects[0]["b"], 0.0)
        self.assertEqual(rects[0]["angle_deg"], 45)
        self.assertAlmostEqual(rects[1]["a"], -6.0)
        self.assertAlmostEqual(rects[1]["b"], 0.0)
        self.assertEqual(rects[1]["angle_deg"], 90)

    def test_legacy_single_mount_still_works(self) -> None:
        component = {
            "id": "legacy",
            "geometry": {
                "type": "circle",
                "radius_mm": 5,
                "mount": {
                    "type": "rectangle",
                    "width_mm": 3,
                    "height_mm": 1.5,
                    "offset_mm": 7.8,
                    "direction": "top",
                    "rotation_deg": -90,
                },
            },
        }
        cutouts = _cutouts_from_component(
            component,
            component_id="legacy",
            panel_id="panel",
            x_mm=75,
            y_mm=37.5,
            panel_width_mm=150,
            panel_height_mm=75,
        )
        rect = next(item for item in cutouts if item["kind"] == "rectangle")
        self.assertAlmostEqual(rect["a"], 7.8)
        self.assertAlmostEqual(rect["b"], 0.0)
        self.assertEqual(rect["angle_deg"], -90)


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
        self.assertEqual(len(instances[0]["component_holes"]), 2)
        kinds = {item["kind"] for item in instances[0]["component_holes"]}
        self.assertEqual(kinds, {"circle", "rectangle"})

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
        self.assertIn("holes=[[0,-82.5,5]]", body)
        self.assertIn("rect_holes=[[7.8,-82.5,3,1.5,-90]]", body)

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
        self.assertEqual(defines["holes"], "[[0,-82.5,5]]")
        self.assertEqual(defines["rect_holes"], "[[7.8,-82.5,3,1.5,-90]]")


if __name__ == "__main__":
    unittest.main()
