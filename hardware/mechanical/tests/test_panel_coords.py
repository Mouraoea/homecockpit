"""Tests for panel-local coordinate conventions."""

from __future__ import annotations

import unittest

from cockpit_mechanical.panels.panel_coords import (
    panel_local_uv_to_centered,
    panel_uv_delta_to_centered_delta,
    segment_center_b_mm,
)


class TestPanelLocalUv(unittest.TestCase):
    def test_front_up_left_origin(self) -> None:
        a, b = panel_local_uv_to_centered("front", 0, 0, width_mm=150, height_mm=120)
        self.assertEqual(a, -75.0)
        self.assertEqual(b, 60.0)

    def test_front_center(self) -> None:
        a, b = panel_local_uv_to_centered("front", 75, 60, width_mm=150, height_mm=120)
        self.assertEqual(a, 0.0)
        self.assertEqual(b, 0.0)

    def test_back_mirrors_horizontal(self) -> None:
        a, b = panel_local_uv_to_centered("back", 0, 0, width_mm=150, height_mm=120)
        self.assertEqual(a, 75.0)
        self.assertEqual(b, 60.0)

    def test_left_mirrors_horizontal(self) -> None:
        a, b = panel_local_uv_to_centered("left", 0, 0, width_mm=240, height_mm=120)
        self.assertEqual(a, 120.0)
        self.assertEqual(b, 60.0)

    def test_right_up_left_origin(self) -> None:
        a, b = panel_local_uv_to_centered("right", 0, 0, width_mm=240, height_mm=120)
        self.assertEqual(a, -120.0)
        self.assertEqual(b, 60.0)

    def test_left_center(self) -> None:
        a, b = panel_local_uv_to_centered("left", 120, 60, width_mm=240, height_mm=120)
        self.assertEqual(a, 0.0)
        self.assertEqual(b, 0.0)

    def test_right_center(self) -> None:
        a, b = panel_local_uv_to_centered("right", 120, 60, width_mm=240, height_mm=120)
        self.assertEqual(a, 0.0)
        self.assertEqual(b, 0.0)

    def test_mount_delta_left(self) -> None:
        self.assertEqual(panel_uv_delta_to_centered_delta("left", 7.8, 0), (-7.8, 0.0))

    def test_mount_delta_right(self) -> None:
        self.assertEqual(panel_uv_delta_to_centered_delta("right", 7.8, 0), (7.8, 0.0))

    def test_top_up_left_origin(self) -> None:
        a, b = panel_local_uv_to_centered("top", 0, 0, width_mm=150, height_mm=240)
        self.assertEqual(a, -75.0)
        self.assertEqual(b, 120.0)

    def test_top_center(self) -> None:
        a, b = panel_local_uv_to_centered("top", 75, 120, width_mm=150, height_mm=240)
        self.assertEqual(a, 0.0)
        self.assertEqual(b, 0.0)

    def test_mount_delta_top(self) -> None:
        self.assertEqual(panel_uv_delta_to_centered_delta("top", 0, 7.8), (0.0, -7.8))

    def test_bottom_up_right_origin(self) -> None:
        """u=0 at global X=width; +u toward -X; v=0 at panel top edge."""
        a, b = panel_local_uv_to_centered("bottom", 0, 0, width_mm=150, height_mm=240)
        self.assertEqual(a, 75.0)
        self.assertEqual(b, 120.0)

    def test_bottom_center(self) -> None:
        a, b = panel_local_uv_to_centered("bottom", 75, 120, width_mm=150, height_mm=240)
        self.assertEqual(a, 0.0)
        self.assertEqual(b, 0.0)

    def test_mount_delta_bottom(self) -> None:
        self.assertEqual(panel_uv_delta_to_centered_delta("bottom", 7.8, 0), (-7.8, 0.0))

    def test_mount_delta_front(self) -> None:
        self.assertEqual(panel_uv_delta_to_centered_delta("front", 7.8, 0), (7.8, 0.0))

    def test_mount_delta_back(self) -> None:
        self.assertEqual(panel_uv_delta_to_centered_delta("back", 7.8, 0), (-7.8, 0.0))


class TestSegmentCenter(unittest.TestCase):
    def test_top_segment_at_face_top(self) -> None:
        center_b = segment_center_b_mm(
            v_offset_units=0,
            seg_span_v_units=5,
            full_span_v_units=16,
        )
        self.assertEqual(center_b, 82.5)

    def test_front_segment_at_face_top(self) -> None:
        center_b = segment_center_b_mm(
            v_offset_units=0,
            seg_span_v_units=5,
            full_span_v_units=8,
        )
        self.assertEqual(center_b, 22.5)


if __name__ == "__main__":
    unittest.main()
