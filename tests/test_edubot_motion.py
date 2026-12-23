import tempfile
import unittest
from pathlib import Path
from PIL import Image

from tools.edubot_motion import render_animation, render_frame


class EduBotMotionTests(unittest.TestCase):
    def test_renders_transparent_frame_and_rotates_layer(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            part = Image.new("RGBA", (8, 4), (255, 0, 0, 255))
            part.save(root / "part.png")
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

    def test_animation_requires_frames(self):
        with self.assertRaises(ValueError):
            render_animation({"canvas":{"width":1,"height":1},"layers":[]}, {}, Path("."))


if __name__ == "__main__":
    unittest.main()
