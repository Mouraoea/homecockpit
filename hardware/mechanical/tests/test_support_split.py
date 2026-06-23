"""Tests for support beam print-length splitting."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent.parent / "lib"
sys.path.insert(0, str(LIB_DIR))

from hr_support_split import (  # noqa: E402
    MAX_PRINT_UNITS,
    segment_count,
    split_support_units,
    validate_split,
)


class TestSegmentCount(unittest.TestCase):
    def test_single_segment(self) -> None:
        self.assertEqual(segment_count(1), 1)
        self.assertEqual(segment_count(16), 1)

    def test_two_segments(self) -> None:
        self.assertEqual(segment_count(17), 2)
        self.assertEqual(segment_count(32), 2)
        self.assertEqual(segment_count(33), 2)

    def test_three_or_more(self) -> None:
        self.assertEqual(segment_count(34), 3)
        self.assertEqual(segment_count(49), 3)
        self.assertEqual(segment_count(50), 3)
        self.assertEqual(segment_count(51), 4)


class TestSplitSupportUnits(unittest.TestCase):
    def test_16(self) -> None:
        self.assertEqual(split_support_units(16), [16])

    def test_17(self) -> None:
        self.assertEqual(split_support_units(17), [8, 8])

    def test_32(self) -> None:
        self.assertEqual(split_support_units(32), [16, 15])

    def test_33(self) -> None:
        self.assertEqual(split_support_units(33), [16, 16])

    def test_34(self) -> None:
        self.assertEqual(split_support_units(34), [11, 11, 10])

    def test_50(self) -> None:
        self.assertEqual(split_support_units(50), [16, 16, 16])

    def test_49(self) -> None:
        self.assertEqual(split_support_units(49), [16, 16, 15])

    def test_span_invariant(self) -> None:
        for length in range(1, 65):
            segments = split_support_units(length)
            validate_split(length, segments)
            self.assertTrue(all(s <= MAX_PRINT_UNITS for s in segments))


if __name__ == "__main__":
    unittest.main()
