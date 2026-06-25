"""Tests for panels-only build filtering."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cockpit_mechanical.convert import filter_build_spec_panels_only, module_to_build_spec
from cockpit_mechanical.pipeline import run_build_pipeline


class TestFilterPanelsOnly(unittest.TestCase):
    def test_keeps_only_requested_side(self) -> None:
        spec = module_to_build_spec("module_prototyping")

        filtered = filter_build_spec_panels_only(spec, ["top"])
        self.assertEqual(filtered["build_mode"], "panels_only")
        self.assertEqual(filtered["panels_only_sides"], ["top"])
        self.assertTrue(all(inst["side"] == "top" for inst in filtered["instances"]))
        self.assertTrue(all(part["type"] == "panel" for part in filtered["parts"]))
        self.assertTrue(all(part["side"] == "top" for part in filtered["parts"]))
        self.assertEqual(filtered["lockpin_total"], 0)

        skus = {part["sku"] for part in filtered["parts"]}
        self.assertEqual(
            skus,
            {
                "HR-PANEL-panel_1-14x4@0",
                "HR-PANEL-panel_1-14x4@5",
                "HR-PANEL-panel_1-14x4@10",
            },
        )
        self.assertEqual(len(filtered["parts"]), 3)
        self.assertNotIn("HR-CONNECTOR-3D3W", skus)

    def test_panels_only_includes_front_panels(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code = run_build_pipeline(
                "module_prototyping",
                Path(tmp),
                skip_render=True,
                panels_only=["front"],
            )
            self.assertEqual(code, 0)
            spec = json.loads((Path(tmp) / "build_spec.json").read_text(encoding="utf-8"))
            self.assertEqual(len(spec["parts"]), 3)
            self.assertEqual(
                {part["sku"] for part in spec["parts"]},
                {
                    "HR-PANEL-panel_1-14x4@0",
                    "HR-PANEL-panel_1-14x4@5",
                    "HR-PANEL-panel_1-14x4@10",
                },
            )
            self.assertTrue(all(part["side"] == "front" for part in spec["parts"]))
            self.assertTrue(all(inst["side"] == "front" for inst in spec["instances"]))


if __name__ == "__main__":
    unittest.main()
