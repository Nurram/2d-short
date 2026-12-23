import tempfile
import unittest
from pathlib import Path
from PIL import Image

from tools.edubot_motion import render_animation, render_frame


class EduBotMotionTests(unittest.TestCase):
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

    def test_animation_requires_frames(self):
        with self.assertRaises(ValueError):
            render_animation({"canvas":{"width":1,"height":1},"layers":[]}, {}, Path("."))


if __name__ == "__main__":
    unittest.main()
