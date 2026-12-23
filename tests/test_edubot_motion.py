import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image

from tools.edubot_motion import _interpolate_pose, render_animation, render_frame


ROOT = Path(__file__).resolve().parents[1]
ANIMATIONS = ROOT / "assets/character/edubot/rig/animations"
LAYOUT_PATH = ROOT / "assets/character/edubot/rig/layout.json"


class EduBotMotionTests(unittest.TestCase):
    def test_new_gesture_configs_reference_existing_rig_layers(self):
        layout = json.loads(LAYOUT_PATH.read_text(encoding="utf-8"))
        known_layers = {layer["name"] for layer in layout["layers"]}
        gesture_files = (
            "explaining.json", "thinking.json", "surprised.json",
            "celebrating.json", "presenting.json",
        )
        for filename in gesture_files:
            with self.subTest(animation=filename):
                animation = json.loads((ANIMATIONS / filename).read_text(encoding="utf-8"))
                self.assertTrue(animation.get("frames"))
                self.assertGreaterEqual(animation.get("transition_steps", 0), 1)
                for frame in animation["frames"]:
                    self.assertLessEqual(set(frame.get("pose", {})), known_layers)

    def test_renders_transparent_frame_and_rotates_layer(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            Image.new("RGBA", (8, 4), (255, 0, 0, 255)).save(root / "part.png")
            layout = {
                "canvas": {"width": 24, "height": 24},
                "anchors": [{"name": "joint", "x": 12, "y": 12}],
                "layers": [{
                    "name": "arm", "file": "part.png",
                    "center_x": 12, "center_y": 12,
                    "width": 8, "height": 4, "pivot": "joint"
                }]
            }
            neutral = render_frame(layout, root, {})
            rotated = render_frame(layout, root, {"arm": 90})
            self.assertEqual(neutral.size, (24, 24))
            self.assertEqual(rotated.size, (24, 24))
            self.assertEqual(neutral.getpixel((0, 0))[3], 0)
            self.assertGreater(sum(p[3] > 0 for p in rotated.getdata()), 0)

    def test_child_inherits_parent_rotation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            Image.new("RGBA", (2, 2), (0, 0, 0, 0)).save(root / "parent.png")
            Image.new("RGBA", (4, 4), (255, 0, 0, 255)).save(root / "child.png")
            layout = {
                "canvas": {"width": 40, "height": 40},
                "anchors": [{"name": "shoulder", "x": 10, "y": 20}],
                "layers": [
                    {"name": "parent", "file": "parent.png",
                     "center_x": 10, "center_y": 20, "width": 2, "height": 2,
                     "pivot": "shoulder"},
                    {"name": "child", "file": "child.png",
                     "center_x": 20, "center_y": 20, "width": 4, "height": 4,
                     "parent": "parent"}
                ]
            }
            neutral = render_frame(layout, root, {})
            rotated = render_frame(layout, root, {"parent": 90})
            self.assertGreater(neutral.getpixel((20, 20))[3], 0)
            self.assertEqual(rotated.getpixel((10, 10))[3], 255)
            self.assertEqual(rotated.getpixel((20, 20))[3], 0)

    def test_rejects_unknown_pivot(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            Image.new("RGBA", (4, 4), (255, 0, 0, 255)).save(root / "part.png")
            layout = {
                "canvas": {"width": 10, "height": 10},
                "anchors": [],
                "layers": [{
                    "name": "arm", "file": "part.png",
                    "center_x": 5, "center_y": 5,
                    "width": 4, "height": 4, "pivot": "missing"
                }]
            }
            with self.assertRaises(ValueError):
                render_frame(layout, root, {"arm": 30})

    def test_rejects_parent_cycles(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            Image.new("RGBA", (2, 2), (255, 0, 0, 255)).save(root / "part.png")
            layout = {
                "canvas": {"width": 10, "height": 10},
                "anchors": [],
                "layers": [
                    {"name": "a", "file": "part.png", "center_x": 2, "center_y": 2,
                     "width": 2, "height": 2, "parent": "b"},
                    {"name": "b", "file": "part.png", "center_x": 5, "center_y": 5,
                     "width": 2, "height": 2, "parent": "a"}
                ]
            }
            with self.assertRaises(ValueError):
                render_frame(layout, root, {})

    def test_pose_interpolation_uses_smoothstep_and_neutral_defaults(self):
        pose = _interpolate_pose({"arm": 0}, {"arm": 20, "hand": 10}, 0.5)
        self.assertAlmostEqual(pose["arm"], 10)
        self.assertAlmostEqual(pose["hand"], 5)

    def test_animation_interpolates_keyframes_and_loops(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            Image.new("RGBA", (4, 4), (255, 0, 0, 255)).save(root / "part.png")
            layout = {
                "canvas": {"width": 16, "height": 16},
                "anchors": [{"name": "joint", "x": 8, "y": 8}],
                "layers": [{
                    "name": "arm", "file": "part.png",
                    "center_x": 8, "center_y": 8, "width": 4, "height": 4,
                    "pivot": "joint"
                }]
            }
            animation = {
                "transition_steps": 3,
                "loop": True,
                "frames": [{"pose": {"arm": 0}}, {"pose": {"arm": 30}}]
            }
            frames = render_animation(layout, animation, root)
            self.assertEqual(len(frames), 6)

            animation["frames"][1]["hold_steps"] = 2
            held_frames = render_animation(layout, animation, root)
            # Two transition segments (3 frames each) plus the two-frame
            # hold on the destination keyframe in this loop.
            self.assertEqual(len(held_frames), 8)
            self.assertTrue(all(frame.size == (16, 16) for frame in held_frames))

    def test_animation_rejects_invalid_transition_steps(self):
        with self.assertRaises(ValueError):
            render_animation(
                {"canvas": {"width": 1, "height": 1}, "layers": []},
                {"transition_steps": 0, "frames": [{"pose": {}}]},
                Path("."),
            )

    def test_animation_requires_frames(self):
        with self.assertRaises(ValueError):
            render_animation({"canvas":{"width":1,"height":1},"layers":[]}, {}, Path("."))


if __name__ == "__main__":
    unittest.main()
