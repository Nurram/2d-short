import tempfile
import unittest
from pathlib import Path
from PIL import Image
from tools.edubot_assemble import assemble, load_layout

class EduBotAssemblyTests(unittest.TestCase):
    def test_assembles_layers_in_order_on_transparent_canvas(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            Image.new("RGBA", (10, 10), (255, 0, 0, 255)).save(root / "red.png")
            Image.new("RGBA", (10, 10), (0, 0, 255, 255)).save(root / "blue.png")
            layout = {"canvas":{"width":30,"height":30},"layers":[
                {"name":"red","file":"red.png","center_x":15,"center_y":15,"width":10,"height":10},
                {"name":"blue","file":"blue.png","center_x":15,"center_y":15,"width":10,"height":10}]}
            result = assemble(layout, root)
            self.assertEqual(result.getpixel((15,15)), (0,0,255,255))
            self.assertEqual(result.getpixel((0,0)), (0,0,0,0))

    def test_layout_rejects_non_positive_canvas(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "layout.json"
            path.write_text('{"canvas":{"width":0,"height":10},"layers":[]}')
            with self.assertRaises(ValueError):
                load_layout(path)

if __name__ == "__main__":
    unittest.main()
