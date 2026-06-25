"""Tests for clipped face segment generation."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent.parent / "lib"
sys.path.insert(0, str(LIB_DIR))

from hr_face_convert import (  # noqa: E402
    face_segment_to_spec,
    load_face_segment_from_path,
    write_face_spec,
)
from hr_faces import (  # noqa: E402
    build_face_segment,
    build_faces,
    face_blank_size_mm,
    validate_face_segment,
)
from hr_frame import Dimensions  # noqa: E402

FACES_DIR = Path(__file__).resolve().parent.parent / "faces"
TOP_UPPER_YAML = FACES_DIR / "top_upper_5u.yaml"


class TestFaceBlankSizeMm(unittest.TestCase):
    def test_top_face_matches_module_build_faces(self) -> None:
        size_mm, thin_axis = face_blank_size_mm("top", 10, 16)
        self.assertEqual(thin_axis, "z")
        self.assertAlmostEqual(size_mm[0], 150.0)
        self.assertAlmostEqual(size_mm[1], 240.0)
        self.assertAlmostEqual(size_mm[2], 2.1)

        dims = Dimensions(width=10, depth=16, height=8)
        instances, _ = build_faces({"top": {"panel": "blank"}}, dims)
        self.assertEqual(instances[0]["size_mm"], size_mm)

    def test_front_face_thin_y(self) -> None:
        size_mm, thin_axis = face_blank_size_mm("front", 10, 8)
        self.assertEqual(thin_axis, "y")
        self.assertAlmostEqual(size_mm[1], 2.1)


class TestValidateFaceSegment(unittest.TestCase):
    def test_rejects_segment_past_face_edge(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            validate_face_segment(
                face="top",
                span_u=10,
                full_span_v=16,
                seg_span_v=5,
                v_offset_units=12,
                panel="blank",
            )
        self.assertIn("exceeds face", str(ctx.exception))

    def test_rejects_height_only_panel_for_standalone(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            build_face_segment({"id": "panel_1", "height": 5})
        self.assertIn("only height", str(ctx.exception))


class TestBuildFaceSegment(unittest.TestCase):
    def test_top_upper_5u(self) -> None:
        definition = {
            "id": "top_upper_5u",
            "face": "top",
            "span_u": 10,
            "full_span_v": 16,
            "segment": {"span_v": 5, "v_offset": 11},
            "panel": "blank",
        }
        spec = build_face_segment(definition)

        self.assertEqual(spec["id"], "top_upper_5u")
        self.assertEqual(spec["face"], "top")
        self.assertEqual(spec["seg_span_v"], 5)
        self.assertEqual(spec["v_offset_units"], 11)
        self.assertEqual(spec["thin_axis"], "z")
        self.assertEqual(spec["sku"], "HR-FACE-BLANK-10x5@11")
        self.assertAlmostEqual(spec["size_mm"][0], 150.0)
        self.assertAlmostEqual(spec["size_mm"][1], 240.0)
        self.assertAlmostEqual(spec["size_mm"][2], 2.1)


class TestFaceConvert(unittest.TestCase):
    def test_yaml_round_trip(self) -> None:
        self.assertTrue(TOP_UPPER_YAML.is_file())
        definition = load_face_segment_from_path(TOP_UPPER_YAML)
        spec = face_segment_to_spec(definition)

        self.assertEqual(spec["id"], "top_upper_5u")
        self.assertEqual(spec["sku"], "HR-FACE-BLANK-10x5@11")

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            path = write_face_spec(spec, out)
            loaded = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["seg_span_v"], 5)
            self.assertEqual(loaded["v_offset_units"], 11)


if __name__ == "__main__":
    unittest.main()
