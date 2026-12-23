import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tools.edubot_video import (
    _load_gif_frames, _subtitle_at, load_config, parse_srt,
    render_scene_frame, validate_config,
)


class EduBotVideoTests(unittest.TestCase):
    def test_validates_scene_config(self):
        validate_config({"video": {"width": 1080, "height": 1920, "fps": 30},
                         "scenes": [{"duration": 2}]})

    def test_rejects_missing_scenes_and_bad_duration(self):
        with self.assertRaises(ValueError):
            validate_config({"scenes": []})
        with self.assertRaises(ValueError):
            validate_config({"scenes": [{"duration": 0}]})

    def test_rejects_bad_character_settings_and_transition(self):
        with self.assertRaises(ValueError):
            validate_config({"scenes": [{"duration": 1, "character": {"asset": "x", "scale": 0}}]})
        with self.assertRaises(ValueError):
            validate_config({"scenes": [{"duration": 1, "transition": "wipe"}]})

    def test_load_config_resolves_base_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "scene.json"
            path.write_text(json.dumps({"scenes": [{"duration": 1}]}), encoding="utf-8")
            config = load_config(path)
            self.assertEqual(config["_base_dir"], str(path.resolve().parent))

    def test_parses_srt_and_finds_active_subtitle(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "captions.srt"
            path.write_text("1\n00:00:01,000 --> 00:00:02,500\nHalo EduBot!\n",
                            encoding="utf-8")
            cues = parse_srt(path)
            self.assertEqual(cues[0]["start"], 1)
            self.assertEqual(cues[0]["end"], 2.5)
            self.assertEqual(_subtitle_at(cues, 1.5), "Halo EduBot!")
            self.assertIsNone(_subtitle_at(cues, 3))

    def test_missing_srt_fails_clearly(self):
        with self.assertRaises(FileNotFoundError):
            parse_srt(Path("/path/that/does/not/exist.srt"))

    def test_loads_and_loops_gif_frames_by_elapsed_time(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = Image.new("RGBA", (20, 30), "red")
            second = Image.new("RGBA", (20, 30), "blue")
            gif = root / "bot.gif"
            first.save(gif, save_all=True, append_images=[second], duration=[100, 100], loop=0)
            frames, durations = _load_gif_frames(gif)
            self.assertEqual(len(frames), 2)
            self.assertEqual(sum(durations), 200)

    def test_renders_character_and_text_on_requested_canvas(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bot = Image.new("RGBA", (20, 30), "blue")
            bot.save(root / "bot.gif", save_all=True, duration=100, loop=0)
            scene = {"background": "#112233",
                     "character": {"asset": "bot.gif", "x": 0.5, "y": 0.6, "scale": 2},
                     "title": {"text": "Test", "font_size": 20, "y": 10}}
            frame = render_scene_frame(scene, 0, (120, 200), root, animation_cache={})
            self.assertEqual(frame.size, (120, 200))
            self.assertEqual(frame.mode, "RGB")

    def test_missing_character_asset_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):
                render_scene_frame({"character": {"asset": "missing.gif"}}, 0,
                                   (100, 100), Path(temp), animation_cache={})


if __name__ == "__main__":
    unittest.main()
