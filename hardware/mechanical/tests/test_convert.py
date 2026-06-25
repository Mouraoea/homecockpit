"""Golden and integration tests for module conversion and SCAD emit."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cockpit_mechanical.convert import module_to_build_spec
from cockpit_mechanical.paths import MECHANICAL_ROOT
from cockpit_mechanical.pipeline import run_build_pipeline
from cockpit_mechanical.scad import emit_assembly_scad


class TestModuleToBuildSpec(unittest.TestCase):
    def test_module_prototyping_parts_and_instances(self) -> None:
        spec = module_to_build_spec("module_prototyping")

        self.assertEqual(spec["module_id"], "module_prototyping")
        self.assertIn("source_fingerprint", spec)
        self.assertEqual(spec["print_limit_units"], 16)

        skus = sorted(part["sku"] for part in spec["parts"])
        self.assertIn("HR-CONNECTOR-3D3W", skus)
        self.assertIn("HR-LOCKPIN-STANDARD", skus)
        self.assertIn("HR-PANEL-panel_1-10x5@0", skus)

        panel_instances = [inst for inst in spec["instances"] if inst["type"] == "panel"]
        self.assertEqual(len(panel_instances), 6)
        self.assertTrue(all("component_holes" in inst for inst in panel_instances))


class TestEmitAssemblyScad(unittest.TestCase):
    def test_emits_face_segment_call_for_clipped_panel(self) -> None:
        spec = module_to_build_spec("module_prototyping")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            path = emit_assembly_scad(spec, out, MECHANICAL_ROOT)
            content = path.read_text(encoding="utf-8")
            self.assertIn("panel_segment(", content)
            self.assertIn('color("DodgerBlue")', content)
            self.assertIn('color("lightgray")', content)
            self.assertIn("module_prototyping_assembly()", content)


class TestPipelineSkipRender(unittest.TestCase):
    def test_skip_render_produces_build_spec_and_bom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            code = run_build_pipeline("module_radio", out, skip_render=True)
            self.assertEqual(code, 0)
            self.assertTrue((out / "build_spec.json").is_file())
            self.assertTrue((out / "assembly.scad").is_file())
            self.assertTrue((out / "bom.json").is_file())
            self.assertFalse((out / "manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
