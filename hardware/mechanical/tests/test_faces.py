"""Tests for module face panel generation."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent.parent / "lib"
sys.path.insert(0, str(LIB_DIR))

from hr_faces import (  # noqa: E402
    CORNER_CUT_SIDE_MM,
    CORNER_CUT_WIDTH_MM,
    CONNECTOR_OUTER_MM,
    FACE_DEPTH_MM,
    build_faces,
    lockpin_hole_count,
)
from hr_frame import BASE_UNIT_MM, Dimensions  # noqa: E402


class TestFaceDepth(unittest.TestCase):
    def test_face_depth_from_connector_overhang(self) -> None:
        self.assertAlmostEqual(FACE_DEPTH_MM, (CONNECTOR_OUTER_MM - BASE_UNIT_MM) / 2)
        self.assertAlmostEqual(FACE_DEPTH_MM, 2.1)


class TestLockpinHoleCount(unittest.TestCase):
    def test_prototyping_front_face(self) -> None:
        # 10x8 face: 2*(10-2) + 2*(8-2) = 16 + 12 = 28
        self.assertEqual(lockpin_hole_count(10, 8), 28)

    def test_minimum_span(self) -> None:
        self.assertEqual(lockpin_hole_count(3, 3), 4)


class TestBuildFaces(unittest.TestCase):
    def test_blank_front_on_prototyping_module(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        faces_config = {"front": {"panel": "blank"}}
        instances, parts = build_faces(faces_config, dims)

        self.assertEqual(len(instances), 1)
        face = instances[0]
        self.assertEqual(face["id"], "face_front")
        self.assertEqual(face["span_units"], [10, 8])
        self.assertAlmostEqual(face["size_mm"][0], 150.0)
        self.assertAlmostEqual(face["size_mm"][1], 2.1)
        self.assertAlmostEqual(face["size_mm"][2], 120.0)
        self.assertAlmostEqual(face["position"], [75.0, -1.05, 60.0])
        self.assertEqual(
            face["corner_cutout"],
            {"side_mm": CORNER_CUT_SIDE_MM, "width_mm": CORNER_CUT_WIDTH_MM},
        )
        self.assertEqual(face["lockpin_holes"], 28)

        outer_y = face["position"][1] - FACE_DEPTH_MM / 2
        self.assertAlmostEqual(outer_y, BASE_UNIT_MM / 2 - CONNECTOR_OUTER_MM / 2)

        self.assertEqual(len(parts), 1)
        self.assertEqual(parts[0]["sku"], "HR-FACE-BLANK-10x8")
        self.assertEqual(parts[0]["quantity"], 1)

    def test_none_panel_skipped(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        instances, parts = build_faces({"front": {"panel": "none"}}, dims)
        self.assertEqual(instances, [])
        self.assertEqual(parts, [])

    def test_unsupported_panel_raises(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        with self.assertRaises(ValueError):
            build_faces({"front": {"panel": "instrument"}}, dims)


if __name__ == "__main__":
    unittest.main()
