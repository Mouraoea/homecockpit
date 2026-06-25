"""Tests for panel component cutouts."""

from __future__ import annotations

import unittest
from pathlib import Path

from cockpit_mechanical.panels.cutouts import (
    _cutouts_from_component,
    circle_holes_openscad_literal,
    cutout_openscad_literals,
    holes_for_full_blank_render,
    rect_holes_openscad_literal,
    resolve_component_holes,
    segment_v_center_mm,
)
from cockpit_mechanical.yaml_registry import load_component_definition

COMPONENTS_DIR = Path(__file__).resolve().parent.parent / "components"
PANELS_DIR = Path(__file__).resolve().parent.parent / "panels"


class TestComponentDefinitions(unittest.TestCase):
    def test_load_potentiometer(self) -> None:
        component = load_component_definition("potentiometer", COMPONENTS_DIR)
        self.assertEqual(component["geometry"]["type"], "circle")
        self.assertEqual(component["geometry"]["radius_mm"], 4.75)
        mounts = component["geometry"]["mounts"]
        self.assertEqual(len(mounts), 1)
        mount = mounts[0]
        self.assertEqual(mount["offset_mm"], [-7.8, 0])

    def test_load_toggle_switch(self) -> None:
        component = load_component_definition("toggle_switch", COMPONENTS_DIR)
        self.assertEqual(component["geometry"]["type"], "rectangle")
        self.assertEqual(component["geometry"]["width_mm"], 13)
        self.assertEqual(component["geometry"]["height_mm"], 30)


class TestCutoutResolution(unittest.TestCase):
    def test_front_panel_local_coords(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [75, 60]}],
        }
        cutouts = resolve_component_holes(
            panel_def,
            side="front",
            width_mm=150,
            height_mm=120,
            thin_axis="y",
            components_dir=COMPONENTS_DIR,
        )
        circle = next(item for item in cutouts if item["kind"] == "circle")
        rect = next(item for item in cutouts if item["kind"] == "rectangle")
        self.assertEqual(circle["a"], 0.0)
        self.assertEqual(circle["b"], 0.0)
        self.assertAlmostEqual(rect["a"], -7.8)
        self.assertAlmostEqual(rect["b"], 0.0)

    def test_back_panel_mirrors_u(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [75, 60]}],
        }
        cutouts = resolve_component_holes(
            panel_def,
            side="back",
            width_mm=150,
            height_mm=120,
            thin_axis="y",
            components_dir=COMPONENTS_DIR,
        )
        circle = next(item for item in cutouts if item["kind"] == "circle")
        self.assertEqual(circle["a"], 0.0)
        self.assertEqual(circle["b"], 0.0)

    def test_bottom_panel_mirrors_u(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [75, 120]}],
        }
        cutouts = resolve_component_holes(
            panel_def,
            side="bottom",
            width_mm=150,
            height_mm=240,
            thin_axis="z",
            components_dir=COMPONENTS_DIR,
        )
        circle = next(item for item in cutouts if item["kind"] == "circle")
        rect = next(item for item in cutouts if item["kind"] == "rectangle")
        self.assertEqual(circle["a"], 0.0)
        self.assertEqual(circle["b"], 0.0)
        self.assertAlmostEqual(rect["a"], 7.8)
        self.assertAlmostEqual(rect["b"], 0.0)

    def test_left_panel_mirrors_u(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [120, 60]}],
        }
        cutouts = resolve_component_holes(
            panel_def,
            side="left",
            width_mm=240,
            height_mm=120,
            thin_axis="x",
            components_dir=COMPONENTS_DIR,
        )
        circle = next(item for item in cutouts if item["kind"] == "circle")
        rect = next(item for item in cutouts if item["kind"] == "rectangle")
        self.assertEqual(circle["a"], 0.0)
        self.assertEqual(circle["b"], 0.0)
        self.assertAlmostEqual(rect["a"], 7.8)
        self.assertAlmostEqual(rect["b"], 0.0)

    def test_right_panel_mirrors_u(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [120, 60]}],
        }
        cutouts = resolve_component_holes(
            panel_def,
            side="right",
            width_mm=240,
            height_mm=120,
            thin_axis="x",
            components_dir=COMPONENTS_DIR,
        )
        circle = next(item for item in cutouts if item["kind"] == "circle")
        rect = next(item for item in cutouts if item["kind"] == "rectangle")
        self.assertEqual(circle["a"], 0.0)
        self.assertEqual(circle["b"], 0.0)
        self.assertAlmostEqual(rect["a"], -7.8)
        self.assertAlmostEqual(rect["b"], 0.0)

    def test_rectangle_geometry_cutout(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "toggle_switch", "at_mm": [30, 30]}],
        }
        cutouts = resolve_component_holes(
            panel_def,
            side="top",
            width_mm=210,
            height_mm=120,
            thin_axis="z",
            components_dir=COMPONENTS_DIR,
        )
        self.assertEqual(len(cutouts), 1)
        rect = cutouts[0]
        self.assertEqual(rect["kind"], "rectangle")
        self.assertEqual(rect["width_mm"], 13)
        self.assertEqual(rect["height_mm"], 30)
        self.assertEqual(rect["angle_deg"], 0.0)
        self.assertEqual(rect["a"], -75.0)
        self.assertEqual(rect["b"], 30.0)

    def test_hole_outside_panel_raises(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [2, 2]}],
        }
        with self.assertRaises(ValueError):
            resolve_component_holes(
                panel_def,
                side="front",
                width_mm=150,
                height_mm=75,
                thin_axis="y",
                components_dir=COMPONENTS_DIR,
            )

    def test_segment_offset_maps_to_full_blank(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "potentiometer", "at_mm": [20, 10]}],
        }
        cutouts = resolve_component_holes(
            panel_def,
            side="top",
            width_mm=150,
            height_mm=75,
            thin_axis="z",
            components_dir=COMPONENTS_DIR,
        )
        center_b = segment_v_center_mm(
            v_offset_units=0,
            seg_span_v_units=5,
            full_span_v_units=16,
        )
        self.assertEqual(center_b, 82.5)
        shifted = holes_for_full_blank_render(
            cutouts,
            clip_segment=True,
            v_offset_units=0,
            seg_span_v_units=5,
            full_span_v_units=16,
        )
        circle = next(item for item in shifted if item["kind"] == "circle")
        rect = next(item for item in shifted if item["kind"] == "rectangle")
        self.assertEqual(circle["b"], 110.0)
        self.assertEqual(rect["b"], 110.0)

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
            side="front",
            component_id="test_part",
            panel_id="panel",
            u_mm=75,
            v_mm=60,
            panel_width_mm=150,
            panel_height_mm=120,
        )
        rects = [item for item in cutouts if item["kind"] == "rectangle"]
        self.assertEqual(len(rects), 2)
        self.assertAlmostEqual(rects[0]["a"], 3.0)
        self.assertAlmostEqual(rects[0]["b"], 0.0)
        self.assertEqual(rects[0]["angle_deg"], 45)
        self.assertAlmostEqual(rects[1]["a"], 6.0)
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
            side="front",
            component_id="legacy",
            panel_id="panel",
            u_mm=75,
            v_mm=60,
            panel_width_mm=150,
            panel_height_mm=120,
        )
        rect = next(item for item in cutouts if item["kind"] == "rectangle")
        self.assertAlmostEqual(rect["a"], 7.8)
        self.assertAlmostEqual(rect["b"], 0.0)
        self.assertEqual(rect["angle_deg"], -90)


class TestBuildPanelsWithComponents(unittest.TestCase):
    def test_rectangle_component_emits_rect_holes(self) -> None:
        panel_def = {
            "id": "test",
            "components": [{"id": "toggle_switch", "at_mm": [30, 30]}],
        }
        cutouts = resolve_component_holes(
            panel_def,
            side="top",
            width_mm=210,
            height_mm=120,
            thin_axis="z",
            components_dir=COMPONENTS_DIR,
        )
        circles, rects = cutout_openscad_literals(cutouts)
        self.assertEqual(circles, "[]")
        self.assertEqual(rects, "[[-75,30,13,30,0]]")


if __name__ == "__main__":
    unittest.main()
