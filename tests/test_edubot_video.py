import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tools.edubot_video import (
    _character_transform, _load_gif_frames, _subtitle_at, load_config, parse_srt,
    render_scene_frame, validate_config, _draw_subtitle, parse_whisperx_json,
)


class EduBotVideoTests(unittest.TestCase):
    def test_validates_scene_config(self):
        validate_config({"video": {"width": 1080, "height": 1920, "fps": 30},
                         "scenes": [{"duration": 2}]})
        validate_config({"audio": {"tail_silence": 0.5},
                         "scenes": [{"duration": 2}]})
        with self.assertRaises(ValueError):
            validate_config({"audio": {"tail_silence": -0.1},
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

    def test_position_keyframes_interpolate_smoothly(self):
        character = {"x": 0.5, "y": 0.5, "scale": 1,
                     "position_keyframes": [
                         {"at": 0, "x": 0.5, "y": 0.5, "scale": 1},
                         {"at": 2, "x": 0.1, "y": 0.9, "scale": 0.8},
                     ]}
        self.assertEqual(_character_transform(character, 0), (0.5, 0.5, 1.0))
        middle = _character_transform(character, 1)
        self.assertAlmostEqual(middle[0], 0.3)
        self.assertAlmostEqual(middle[1], 0.7)
        self.assertAlmostEqual(middle[2], 0.9)
        self.assertEqual(_character_transform(character, 3), (0.1, 0.9, 0.8))

    def test_position_keyframes_validate_order_and_bounds(self):
        validate_config({"scenes": [{"duration": 3, "character": {
            "asset": "placeholder.gif",
            "position_keyframes": [
                {"at": 0, "x": 0.5, "y": 0.5},
                {"at": 1, "x": 0.1, "y": 0.9},
            ]}}]})
        with self.assertRaises(ValueError):
            validate_config({"scenes": [{"duration": 3, "character": {
                "asset": "placeholder.gif",
                "position_keyframes": [
                    {"at": 1, "x": 0.5, "y": 0.5},
                    {"at": 1, "x": 0.1, "y": 0.9},
                ]}}]})
        with self.assertRaises(ValueError):
            validate_config({"scenes": [{"duration": 3, "character": {
                "asset": "placeholder.gif",
                "position_keyframes": [{"at": 0, "x": 1.2, "y": 0.5}],
            }}]})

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

    def test_whisperx_words_are_split_into_short_exact_phrases(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "narration.json"
            path.write_text(json.dumps({"word_segments": [
                {"word": "Pernah", "start": 1.0, "end": 1.2},
                {"word": "nggak", "start": 1.21, "end": 1.4},
                {"word": "kamu", "start": 1.41, "end": 1.6},
                {"word": "bertanya,", "start": 1.61, "end": 2.0},
                {"word": "kenapa", "start": 2.6, "end": 2.9},
                {"word": "air", "start": 2.91, "end": 3.1},
                {"word": "turun?", "start": 3.11, "end": 3.5},
            ]}), encoding="utf-8")
            cues = parse_whisperx_json(path)
            self.assertEqual([cue["text"] for cue in cues],
                             ["Pernah nggak kamu bertanya,", "kenapa air turun?"])
            self.assertEqual((cues[0]["start"], cues[0]["end"]), (1.0, 2.0))
            self.assertEqual((cues[1]["start"], cues[1]["end"]), (2.6, 3.5))

    def test_whisperx_does_not_create_isolated_word_captions(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "narration.json"
            path.write_text(json.dumps({"word_segments": [
                {"word": "Semakin", "start": 1.0, "end": 1.2},
                {"word": "banyak", "start": 1.21, "end": 1.4},
                {"word": "titik", "start": 1.41, "end": 1.6},
                {"word": "air", "start": 1.61, "end": 1.8},
                {"word": "yang", "start": 1.81, "end": 1.9},
                {"word": "berkumpul,", "start": 1.91, "end": 2.2},
                {"word": "semakin", "start": 2.7, "end": 2.9},
                {"word": "besar", "start": 2.91, "end": 3.1},
                {"word": "dan", "start": 3.11, "end": 3.2},
                {"word": "berat", "start": 3.21, "end": 3.4},
                {"word": "awannya.", "start": 3.41, "end": 3.7},
            ]}), encoding="utf-8")
            cues = parse_whisperx_json(path)
            self.assertTrue(all(len(cue["text"].split()) >= 3 for cue in cues))
            self.assertTrue(all(len(cue["text"]) <= 38 for cue in cues))
            self.assertTrue(all(len(cue["text"].split()) <= 6 for cue in cues))
            self.assertEqual(" ".join(cue["text"] for cue in cues),
                             "Semakin banyak titik air yang berkumpul, semakin besar dan berat awannya.")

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


    def test_validates_expression_event_schedule(self):
        validate_config({"scenes": [{"duration": 3, "character": {
            "animation": "talking.json",
            "expression_events": [
                {"at": 0, "expression": "eyes_a_mouth_019"},
                {"at": 1.5, "expression": "eyes_b_mouth_022"},
            ],
        }}]})
        with self.assertRaises(ValueError):
            validate_config({"scenes": [{"duration": 3, "character": {
                "animation": "talking.json",
                "expression_events": [
                    {"at": 1.5, "expression": "eyes_a_mouth_019"},
                    {"at": 1, "expression": "eyes_b_mouth_022"},
                ],
            }}]})

    def test_renders_rig_animation_and_switches_expression(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rig = root / "rig"
            animations = rig / "animations"
            components = root / "processed"
            animations.mkdir(parents=True)
            components.mkdir()
            Image.new("RGBA", (20, 20), "white").save(components / "head.png")
            Image.new("RGBA", (20, 20), "black").save(components / "component_003.png")
            Image.new("RGBA", (4, 4), (255, 0, 0, 255)).save(components / "component_015.png")
            Image.new("RGBA", (4, 4), (255, 0, 0, 255)).save(components / "component_016.png")
            Image.new("RGBA", (4, 4), (0, 255, 0, 255)).save(components / "component_019.png")
            layout = {"canvas": {"width": 20, "height": 20},
                      "layers": [{"name": "head", "file": "head.png", "center_x": 10,
                                  "center_y": 10, "width": 20, "height": 20}]}
            (rig / "layout.json").write_text(json.dumps(layout), encoding="utf-8")
            (animations / "talking.json").write_text(json.dumps({
                "fps": 10, "transition_steps": 1, "loop": True,
                "frames": [{"pose": {}}, {"pose": {}}],
            }), encoding="utf-8")
            (rig / "expressions.json").write_text(json.dumps({"expressions": {
                "sample": {"eyes": ["component_015.png", "component_016.png"],
                           "mouth": "component_019.png"}
            }}), encoding="utf-8")
            scene = {"background": "#000000", "character": {
                "animation": "rig/animations/talking.json",
                "layout": "rig/layout.json",
                "expression_catalog": "rig/expressions.json",
                "expression_events": [{"at": 0, "expression": "sample"}],
                "x": 0.5, "y": 0.5, "scale": 1,
            }}
            frame = render_scene_frame(scene, 0.1, (40, 40), root, animation_cache={})
            plain_scene = {"background": "#000000", "character": {
                "animation": "rig/animations/talking.json",
                "layout": "rig/layout.json",
                "expression_catalog": "rig/expressions.json",
                "x": 0.5, "y": 0.5, "scale": 1,
            }}
            plain = render_scene_frame(plain_scene, 0.1, (40, 40), root, animation_cache={})
            self.assertEqual(frame.size, (40, 40))
            self.assertNotEqual(list(frame.getdata()), list(plain.getdata()))

    def test_bubble_subtitle_is_drawn_near_character(self):
        canvas = Image.new("RGBA", (540, 960), (0, 0, 0, 0))
        _draw_subtitle(canvas, "Halo EduBot!", Path("."),
                       character_bbox=(350, 500, 500, 800),
                       style={"mode": "bubble", "font_size": 22, "max_width_ratio": 0.68})
        # The bubble should be positioned above and horizontally aligned with EduBot.
        self.assertGreater(canvas.getpixel((425, 460))[3], 0)
        self.assertEqual(canvas.size, (540, 960))

    def test_bubble_subtitle_dimensions_are_uniform(self):
        style = {"mode": "bubble", "font_size": 22, "max_width_ratio": 0.68}
        bounds = []
        for caption in ("Halo, TahuBot!", "Karena udara panas mengembang cepat."):
            canvas = Image.new("RGBA", (540, 960), (0, 0, 0, 0))
            _draw_subtitle(canvas, caption, Path("."), style=style)
            bounds.append(canvas.getchannel("A").getbbox())
        self.assertEqual(bounds[0], bounds[1])

    def test_missing_character_asset_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):
                render_scene_frame({"character": {"asset": "missing.gif"}}, 0,
                                   (100, 100), Path(temp), animation_cache={})


if __name__ == "__main__":
    unittest.main()
