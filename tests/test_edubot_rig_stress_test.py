import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tools.edubot_rig_stress_test import build_cases, inspect_frame, run


class EduBotRigStressTests(unittest.TestCase):
    def test_builds_named_stress_cases_for_all_major_joints(self):
        cases = build_cases()
        names = [case["name"] for case in cases]
        self.assertGreaterEqual(len(cases), 50)
        for expected in ("left_shoulder", "right_shoulder", "left_elbow",
                         "right_elbow", "left_wrist", "right_wrist",
                         "left_hip", "right_hip", "left_knee", "right_knee"):
            self.assertTrue(any(expected in name for name in names), expected)

    def test_inspect_frame_detects_edge_clipping(self):
        image = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        image.putpixel((0, 5), (255, 0, 0, 255))
        result = inspect_frame(image)
        self.assertIn("left", result["clipped_edges"])
        self.assertEqual(result["alpha_pixels"], 1)

    def test_run_writes_contact_sheet_gif_and_report(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            components = root / "components"
            components.mkdir()
            Image.new("RGBA", (8, 8), (255, 0, 0, 255)).save(components / "part.png")
            layout = {
                "canvas": {"width": 32, "height": 32},
                "anchors": [{"name": "joint", "x": 16, "y": 16}],
                "layers": [{
                    "name": "left_upper_arm", "file": "part.png",
                    "center_x": 16, "center_y": 16, "width": 8, "height": 8,
                    "pivot": "joint"
                }]
            }
            layout_path = root / "layout.json"
            layout_path.write_text(__import__("json").dumps(layout))
            output = root / "out"
            report = run(layout_path, components, output, columns=2)
            self.assertEqual(report["case_count"], len(build_cases()))
            self.assertTrue((output / "rig_stress_contact_sheet.png").is_file())
            self.assertTrue((output / "rig_stress.gif").is_file())
            self.assertTrue((output / "rig_stress_report.json").is_file())


if __name__ == "__main__":
    unittest.main()
