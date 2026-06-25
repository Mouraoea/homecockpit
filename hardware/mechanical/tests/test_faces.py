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
    FaceHeightBudgetExceeded,
    build_faces,
    lockpin_hole_count,
    resolve_panel_stack,
)
from hr_frame import BASE_UNIT_MM, Dimensions  # noqa: E402

FACES_DIR = Path(__file__).resolve().parent.parent / "faces"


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
            build_faces({"front": {"panel": "instrument"}}, dims, FACES_DIR)

    def test_panel_list_with_blank_fill(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        instances, parts = build_faces(
            {"top": {"panel": ["panel_1", "blank"]}},
            dims,
            FACES_DIR,
        )
        self.assertEqual(len(instances), 2)
        self.assertEqual(instances[0]["panel"], "panel_1")
        self.assertEqual(instances[0]["seg_span_v_units"], 5)
        self.assertEqual(instances[0]["v_offset_units"], 0)
        self.assertTrue(instances[0]["clip_segment"])
        self.assertEqual(instances[1]["panel"], "blank")
        self.assertEqual(instances[1]["seg_span_v_units"], 11)
        self.assertEqual(instances[1]["v_offset_units"], 5)

        skus = {part["sku"] for part in parts}
        self.assertIn("HR-FACE-panel_1-10x5@0", skus)
        self.assertIn("HR-FACE-BLANK-10x11@5", skus)

    def test_panel_list_with_trailing_none(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        instances, parts = build_faces(
            {"top": {"panel": ["panel_1", "none"]}},
            dims,
            FACES_DIR,
        )
        self.assertEqual(len(instances), 1)
        self.assertEqual(instances[0]["panel"], "panel_1")
        self.assertEqual(parts[0]["quantity"], 1)

    def test_panel_list_with_middle_none_gap(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        instances, parts = build_faces(
            {"top": {"panel": ["panel_1", "none", "panel_1"]}},
            dims,
            FACES_DIR,
        )
        self.assertEqual(len(instances), 2)
        offsets = {inst["v_offset_units"]: inst for inst in instances}
        self.assertEqual(offsets[0]["panel"], "panel_1")
        self.assertEqual(offsets[0]["seg_span_v_units"], 5)
        self.assertEqual(offsets[11]["panel"], "panel_1")
        self.assertEqual(offsets[11]["seg_span_v_units"], 5)

        skus = {part["sku"] for part in parts}
        self.assertIn("HR-FACE-panel_1-10x5@0", skus)
        self.assertIn("HR-FACE-panel_1-10x5@11", skus)

    def test_panel_list_with_middle_blank_gap(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        instances, parts = build_faces(
            {"top": {"panel": ["panel_1", "blank", "panel_1"]}},
            dims,
            FACES_DIR,
        )
        self.assertEqual(len(instances), 3)
        offsets = {inst["v_offset_units"]: inst for inst in instances}
        self.assertEqual(offsets[0]["panel"], "panel_1")
        self.assertEqual(offsets[5]["panel"], "blank")
        self.assertEqual(offsets[5]["seg_span_v_units"], 6)
        self.assertEqual(offsets[11]["panel"], "panel_1")

    def test_panel_list_with_sized_none_and_split(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        instances, _ = build_faces(
            {
                "top": {
                    "panel": [
                        {"none": 5},
                        "panel_1",
                        "none",
                        "panel_1",
                    ]
                }
            },
            dims,
            FACES_DIR,
        )
        self.assertEqual(len(instances), 2)
        offsets = {inst["v_offset_units"]: inst for inst in instances}
        self.assertEqual(offsets[5]["panel"], "panel_1")
        self.assertEqual(offsets[5]["seg_span_v_units"], 5)
        self.assertEqual(offsets[11]["panel"], "panel_1")

    def test_panel_list_with_sized_blank_sequential(self) -> None:
        dims = Dimensions(width=10, depth=16, height=8)
        instances, _ = build_faces(
            {"top": {"panel": [{"none": 5}, "panel_1", {"blank": 6}]}},
            dims,
            FACES_DIR,
        )
        self.assertEqual(len(instances), 2)
        offsets = {inst["v_offset_units"]: inst for inst in instances}
        self.assertEqual(offsets[5]["panel"], "panel_1")
        self.assertEqual(offsets[10]["panel"], "blank")
        self.assertEqual(offsets[10]["seg_span_v_units"], 6)

    def test_resolve_panel_stack_rejects_total_height_overflow(self) -> None:
        with self.assertRaises(FaceHeightBudgetExceeded) as ctx:
            resolve_panel_stack(
                [{"none": 5}, "panel_1", "panel_1", "panel_1"],
                face="top",
                span_u=10,
                full_span_v=16,
                faces_dir=FACES_DIR,
            )
        self.assertIn("exceed face span", str(ctx.exception))

    def test_resolve_panel_stack_rejects_overflow(self) -> None:
        with self.assertRaises(ValueError):
            resolve_panel_stack(
                ["panel_1", "panel_1"],
                face="top",
                span_u=10,
                full_span_v=16,
                faces_dir=FACES_DIR,
            )

    def test_resolve_panel_stack_rejects_low_high_overlap(self) -> None:
        with self.assertRaises(FaceHeightBudgetExceeded) as ctx:
            resolve_panel_stack(
                ["panel_1", "panel_1", "none", "panel_1", "panel_1"],
                face="top",
                span_u=10,
                full_span_v=16,
                faces_dir=FACES_DIR,
            )
        self.assertIn("exceed face span", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
