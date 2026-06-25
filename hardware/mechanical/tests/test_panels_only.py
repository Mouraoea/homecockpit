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
        self.assertGreater(len(spec["parts"]), 1)

        filtered = filter_build_spec_panels_only(spec, ["top"])
        self.assertEqual(filtered["build_mode"], "panels_only")
        self.assertEqual(filtered["panels_only_sides"], ["top"])
        self.assertTrue(all(inst["side"] == "top" for inst in filtered["instances"]))
        self.assertTrue(all(part["type"] == "panel" for part in filtered["parts"]))
        self.assertEqual(filtered["lockpin_total"], 0)

        skus = {part["sku"] for part in filtered["parts"]}
        self.assertIn("HR-PANEL-panel_1-10x5@0", skus)
        self.assertNotIn("HR-CONNECTOR-3D3W", skus)

    def test_empty_side_warns_in_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code = run_build_pipeline(
                "module_prototyping",
                Path(tmp),
                skip_render=True,
                panels_only=["front"],
            )
            self.assertEqual(code, 0)
            spec = json.loads((Path(tmp) / "build_spec.json").read_text(encoding="utf-8"))
            self.assertEqual(spec["parts"], [])


if __name__ == "__main__":
    unittest.main()
