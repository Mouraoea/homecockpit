"""Tests for assembly preview coloring."""

from __future__ import annotations

import unittest

from cockpit_mechanical.scad.assembly_colors import preview_color_for_instance


class TestAssemblyPreviewColors(unittest.TestCase):
    def test_panel_defaults_to_blue(self) -> None:
        color = preview_color_for_instance(
            {"type": "panel", "side": "front"},
            {"enabled": True, "panel_color": "DodgerBlue"},
        )
        self.assertEqual(color, "DodgerBlue")

    def test_side_override(self) -> None:
        color = preview_color_for_instance(
            {"type": "panel", "side": "top"},
            {
                "enabled": True,
                "panel_color": "blue",
                "panels_by_side": {"top": "Navy"},
            },
        )
        self.assertEqual(color, "Navy")

    def test_frame_color(self) -> None:
        color = preview_color_for_instance(
            {"type": "connector"},
            {"enabled": True, "frame_color": "lightgray"},
        )
        self.assertEqual(color, "lightgray")

    def test_disabled_returns_none(self) -> None:
        self.assertIsNone(
            preview_color_for_instance(
                {"type": "panel", "side": "front"},
                {"enabled": False},
            )
        )


if __name__ == "__main__":
    unittest.main()
