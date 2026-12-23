"""Integration regression tests for the production EduBot rig.

These tests render all 48 real stress poses against the committed sprite assets.
They fail on canvas-edge clipping, missing assets, invalid pivots, or broken
parent references. The contact sheet/GIF remain visual-review artifacts.
"""
import json
import unittest
from pathlib import Path

from tools.edubot_rig_stress_test import build_cases, inspect_frame, render_pose

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "assets/character/edubot"
LAYOUT_PATH = BASE / "rig/layout.json"
COMPONENTS = BASE / "processed"


class EduBotProductionRigRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout = json.loads(LAYOUT_PATH.read_text(encoding="utf-8"))
        cls.layers = {layer["name"]: layer for layer in cls.layout["layers"]}
        cls.anchors = {anchor["name"] for anchor in cls.layout.get("anchors", [])}

    def test_layout_references_existing_components_and_valid_anchors(self):
        self.assertGreater(self.layout["canvas"]["width"], 0)
        self.assertGreater(self.layout["canvas"]["height"], 0)
        self.assertEqual(len(self.layers), len(self.layout["layers"]))
        for layer in self.layout["layers"]:
            with self.subTest(layer=layer["name"]):
                self.assertTrue((COMPONENTS / layer["file"]).is_file())
                if layer.get("pivot"):
                    self.assertIn(layer["pivot"], self.anchors)
                if layer.get("parent"):
                    self.assertIn(layer["parent"], self.layers)

    def test_parent_hierarchies_are_acyclic(self):
        for name in self.layers:
            seen = set()
            current = name
            while current:
                self.assertNotIn(current, seen, f"Hierarchy cycle at {current}")
                seen.add(current)
                current = self.layers[current].get("parent")

    def test_all_48_production_stress_poses_render_without_canvas_clipping(self):
        cases = build_cases()
        self.assertEqual(len(cases), 48)
        failures = []
        for case in cases:
            frame = render_pose(self.layout, COMPONENTS, case["pose"])
            self.assertEqual(
                frame.size,
                (self.layout["canvas"]["width"], self.layout["canvas"]["height"]),
                case["name"],
            )
            result = inspect_frame(frame)
            if result["bbox"] is None or result["clipped_edges"]:
                failures.append(
                    f'{case["name"]}: bbox={result["bbox"]}, '
                    f'edges={result["clipped_edges"]}'
                )
        self.assertFalse(
            failures,
            "Production rig clips the canvas in these poses:\\n" + "\\n".join(failures),
        )


if __name__ == "__main__":
    unittest.main()
