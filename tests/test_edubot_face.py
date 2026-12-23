import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tools.edubot_face import compose_face


class EduBotFaceTests(unittest.TestCase):
    def test_default_expression_preserves_original_head_pixels(self):
        head = Image.new("RGBA", (100, 80), (20, 40, 60, 255))
        with tempfile.TemporaryDirectory() as temp:
            result = compose_face(head, Path(temp), None)
        self.assertEqual(list(result.getdata()), list(head.getdata()))

    def test_custom_expression_composites_screen_eyes_and_mouth(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            Image.new("RGBA", (70, 50), (0, 0, 0, 255)).save(root / "component_003.png")
            Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(root / "component_015.png")
            Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(root / "component_016.png")
            Image.new("RGBA", (10, 5), (255, 0, 0, 255)).save(root / "component_019.png")
            head = Image.new("RGBA", (100, 80), (255, 255, 255, 255))
            result = compose_face(head, root, {
                "eyes": ["component_015.png", "component_016.png"],
                "mouth": "component_019.png",
            })
        self.assertEqual(result.size, head.size)
        self.assertEqual(result.getpixel((50, 59)), (255, 0, 0, 255))
        self.assertNotEqual(list(result.getdata()), list(head.getdata()))

    def test_rejects_invalid_eye_pair(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            Image.new("RGBA", (20, 20), (0, 0, 0, 255)).save(root / "component_003.png")
            with self.assertRaises(ValueError):
                compose_face(Image.new("RGBA", (40, 40)), root,
                             {"eyes": ["component_015.png"]})


if __name__ == "__main__":
    unittest.main()
