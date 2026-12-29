#!/usr/bin/env python3
"""Compose scene-based vertical EduBot Shorts videos with Pillow and FFmpeg.

Run from the repository root:
  python tools/edubot_video.py --config assets/video_templates/shorts_example.json
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageSequence

try:
    from tools.edubot_motion import render_animation
except ModuleNotFoundError:  # Support direct execution from the repository root.
    from edubot_motion import render_animation

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "assets/video_templates/shorts_example.json"
DEFAULT_OUTPUT = ROOT / "output/edubot_short.mp4"


def resolve_path(value: str | None, base_dir: Path) -> Path | None:
    if not value:
        return None
    path = Path(value).expanduser()
    return path if path.is_absolute() else (base_dir / path).resolve()


def load_config(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    validate_config(data)
    data["_base_dir"] = str(path.resolve().parent)
    return data


def validate_config(config: dict[str, Any]) -> None:
    size = config.get("video", {})
    width, height = size.get("width", 1080), size.get("height", 1920)
    fps = size.get("fps", 30)
    if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
        raise ValueError("video.width and video.height must be positive integers")
    if not isinstance(fps, int) or not 1 <= fps <= 60:
        raise ValueError("video.fps must be an integer from 1 to 60")
    scenes = config.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("config must contain a non-empty scenes array")
    tail_silence = config.get("audio", {}).get("tail_silence", 0)
    if (not isinstance(tail_silence, (int, float))
            or not math.isfinite(tail_silence) or tail_silence < 0):
        raise ValueError("audio.tail_silence must be a finite number >= 0")
    for index, scene in enumerate(scenes, 1):
        duration = scene.get("duration")
        if not isinstance(duration, (int, float)) or duration <= 0:
            raise ValueError(f"scene {index}: duration must be > 0")
        character = scene.get("character", {})
        if character and not (character.get("asset") or character.get("animation")):
            raise ValueError(f"scene {index}: character.asset or character.animation is required")
        if character.get("scale", 1) <= 0:
            raise ValueError(f"scene {index}: character.scale must be > 0")
        opacity = character.get("opacity", 1)
        if not 0 <= opacity <= 1:
            raise ValueError(f"scene {index}: character.opacity must be between 0 and 1")
        if character.get("animation") and character.get("asset"):
            raise ValueError(f"scene {index}: use character.animation or character.asset, not both")
        position_frames = character.get("position_keyframes", [])
        if not isinstance(position_frames, list):
            raise ValueError(f"scene {index}: character.position_keyframes must be an array")
        previous_position_at = -1.0
        for keyframe in position_frames:
            at = keyframe.get("at")
            if not isinstance(at, (int, float)) or at < 0 or at <= previous_position_at:
                raise ValueError(f"scene {index}: position keyframe times must be non-negative and strictly increasing")
            for coordinate in ("x", "y"):
                value = keyframe.get(coordinate)
                if not isinstance(value, (int, float)) or not 0 <= value <= 1:
                    raise ValueError(f"scene {index}: position keyframe {coordinate} must be between 0 and 1")
            if "scale" in keyframe and (not isinstance(keyframe["scale"], (int, float)) or keyframe["scale"] <= 0):
                raise ValueError(f"scene {index}: position keyframe scale must be > 0")
            easing = keyframe.get("easing", "ease_in_out")
            if easing not in ("linear", "ease_in", "ease_out", "ease_in_out"):
                raise ValueError(f"scene {index}: unsupported position easing {easing!r}")
            previous_position_at = float(at)
        events = character.get("expression_events", [])
        if not isinstance(events, list):
            raise ValueError(f"scene {index}: character.expression_events must be an array")
        previous_at = -1.0
        for event in events:
            at = event.get("at")
            if not isinstance(at, (int, float)) or at < 0 or at < previous_at:
                raise ValueError(f"scene {index}: expression event times must be non-negative and ordered")
            if not isinstance(event.get("expression"), str) or not event["expression"]:
                raise ValueError(f"scene {index}: every expression event needs an expression key")
            previous_at = float(at)
        transition = scene.get("transition", "cut")
        if transition not in ("cut", "fade"):
            raise ValueError(f"scene {index}: transition must be 'cut' or 'fade'")


def parse_whisperx_json(path: Path | None, max_chars: int = 38, max_words: int = 6,
                       min_words: int = 3) -> list[dict[str, Any]]:
    """Split WhisperX timings into short phrases and rebalance short tails."""
    if path is None:
        return []
    if not path.is_file():
        raise FileNotFoundError(f"Subtitle file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    words = data.get("word_segments", [])
    if not words:
        return [{"start": float(item["start"]), "end": float(item["end"]),
                 "text": str(item["text"]).strip()}
                for item in data.get("segments", []) if str(item.get("text", "")).strip()]

    groups: list[dict[str, Any]] = []
    group: list[dict[str, Any]] = []
    sentence_index = 0

    def add_group() -> None:
        if group:
            groups.append({"words": list(group), "sentence": sentence_index})
            group.clear()

    def fits(left: list[dict[str, Any]], right: list[dict[str, Any]]) -> bool:
        combined = left + right
        phrase = " ".join(item["word"] for item in combined)
        return len(combined) <= max_words and len(phrase) <= max_chars

    for raw in words:
        word = {**raw, "word": str(raw.get("word", "")).strip()}
        if not word["word"]:
            continue
        if group:
            previous = group[-1]
            candidate = " ".join([*(item["word"] for item in group), word["word"]])
            pause = float(word["start"]) - float(previous["end"])
            punctuation = str(previous["word"]).endswith((",", ".", "!", "?", ";", ":"))
            should_split = (
                pause > 0.55 or punctuation or len(group) >= max_words
                or len(candidate) > max_chars
            )
            if should_split:
                add_group()
        group.append(word)
        if word["word"].endswith((".", "!", "?", ";", ":")):
            add_group()
            sentence_index += 1
    add_group()

    # Move words across artificial boundaries so short tails do not become
    # isolated captions. Never move words across a sentence-ending boundary.
    for index in range(len(groups) - 1):
        current = groups[index]
        following = groups[index + 1]
        if current["sentence"] != following["sentence"]:
            continue
        while (len(current["words"]) < min_words
               and len(following["words"]) > min_words
               and fits(current["words"], following["words"][:1])):
            current["words"].append(following["words"].pop(0))
        if (len(current["words"]) < min_words
                and fits(current["words"], following["words"])):
            current["words"].extend(following["words"])
            following["words"].clear()

    for index in range(len(groups) - 1, 0, -1):
        current = groups[index]
        previous = groups[index - 1]
        if current["sentence"] != previous["sentence"]:
            continue
        while len(current["words"]) < min_words and len(previous["words"]) > min_words:
            moved = previous["words"][-1]
            remaining = previous["words"][:-1]
            candidate = [moved] + current["words"]
            if len(remaining) < min_words or not fits(remaining, []) or not fits(candidate, []):
                break
            previous["words"].pop()
            current["words"].insert(0, moved)
        if len(current["words"]) < min_words and fits(previous["words"], current["words"]):
            previous["words"].extend(current["words"])
            current["words"].clear()

    cues = []
    for item in groups:
        phrase_words = item["words"]
        if not phrase_words:
            continue
        cues.append({
            "start": float(phrase_words[0]["start"]),
            "end": float(phrase_words[-1]["end"]),
            "text": " ".join(word["word"] for word in phrase_words),
        })
    return cues

def parse_subtitles(path: Path | None) -> list[dict[str, Any]]:
    if path is not None and path.suffix.lower() == ".json":
        return parse_whisperx_json(path)
    return parse_srt(path)


def parse_srt(path: Path | None) -> list[dict[str, Any]]:
    if path is None:
        return []
    if not path.is_file():
        raise FileNotFoundError(f"Subtitle file not found: {path}")
    content = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    cues = []
    for block in content.strip().split("\n\n"):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        time_line = next((line for line in lines if "-->" in line), None)
        if not time_line:
            continue
        start, end = [part.strip().split()[0] for part in time_line.split("-->")]
        def seconds(value: str) -> float:
            hh, mm, rest = value.replace(",", ".").split(":")
            return int(hh) * 3600 + int(mm) * 60 + float(rest)
        cue_text = "\n".join(lines[lines.index(time_line) + 1:])
        cues.append({"start": seconds(start), "end": seconds(end), "text": cue_text})
    return cues


def _font(size: int, font_path: Path | None = None) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [font_path] if font_path else []
    candidates += [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
    ]
    for candidate in candidates:
        if candidate and candidate.is_file():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def _cover(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    width, height = size
    ratio = max(width / image.width, height / image.height)
    resized = image.resize((math.ceil(image.width * ratio), math.ceil(image.height * ratio)),
                           Image.Resampling.LANCZOS)
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height)).convert("RGBA")


def _load_gif_frames(path: Path) -> tuple[list[Image.Image], list[int]]:
    if not path.is_file():
        raise FileNotFoundError(f"Character animation not found: {path}")
    frames, durations = [], []
    with Image.open(path) as gif:
        for frame in ImageSequence.Iterator(gif):
            frames.append(frame.convert("RGBA").copy())
            durations.append(max(1, int(frame.info.get("duration", gif.info.get("duration", 100)))))
    if not frames:
        raise ValueError(f"Animation has no frames: {path}")
    return frames, durations


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: Any, max_width: int) -> list[str]:
    lines = []
    for paragraph in text.splitlines() or [""]:
        words, current = paragraph.split(), ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        lines.append(current)
    return lines


def _draw_text(canvas: Image.Image, spec: dict[str, Any], base_dir: Path,
               default_size: int = 64) -> None:
    text = str(spec.get("text", ""))
    if not text:
        return
    draw = ImageDraw.Draw(canvas)
    font_path = resolve_path(spec.get("font"), base_dir)
    font = _font(int(spec.get("font_size", default_size)), font_path)
    margin = int(spec.get("margin", 72))
    max_width = int(spec.get("max_width", canvas.width - margin * 2))
    lines = _wrap_text(draw, text, font, max_width)
    spacing = int(spec.get("line_spacing", 12))
    boxes = [draw.textbbox((0, 0), line, font=font, stroke_width=int(spec.get("stroke_width", 0)))
             for line in lines]
    heights = [box[3] - box[1] for box in boxes]
    total_height = sum(heights) + spacing * max(0, len(lines) - 1)
    y_spec = spec.get("y", "top")
    if y_spec == "center":
        y = (canvas.height - total_height) // 2
    elif y_spec == "bottom":
        y = canvas.height - margin - total_height
    else:
        y = int(y_spec) if isinstance(y_spec, (int, float)) else margin
    align = spec.get("align", "center")
    for line, box, line_height in zip(lines, boxes, heights):
        line_width = box[2] - box[0]
        if align == "left":
            x = margin
        elif align == "right":
            x = canvas.width - margin - line_width
        else:
            x = (canvas.width - line_width) // 2
        draw.text((x, y), line, font=font, fill=spec.get("color", "#ffffff"),
                  stroke_width=int(spec.get("stroke_width", 0)),
                  stroke_fill=spec.get("stroke_color", "#14233b"))
        y += line_height + spacing


def _draw_subtitle(canvas: Image.Image, text: str, base_dir: Path,
                   character_bbox: tuple[int, int, int, int] | None = None,
                   style: dict[str, Any] | None = None) -> None:
    style = style or {}
    draw = ImageDraw.Draw(canvas)
    if style.get("mode") != "bubble":
        font = _font(max(24, canvas.width // 25))
        margin = max(36, canvas.width // 18)
        lines = _wrap_text(draw, text, font, canvas.width - margin * 2)
        line_height = max(draw.textbbox((0, 0), line, font=font)[3] for line in lines) + 10
        pad = 22
        height = len(lines) * line_height + pad * 2
        top = canvas.height - max(150, canvas.height // 10) - height
        draw.rounded_rectangle((margin, top, canvas.width - margin, top + height),
                               radius=18, fill=(5, 15, 30, 205))
        y = top + pad
        for line in lines:
            width = draw.textbbox((0, 0), line, font=font)[2]
            draw.text(((canvas.width - width) // 2, y), line, font=font, fill="white")
            y += line_height
        return

    scale = canvas.width / 540
    font = _font(max(18, round(float(style.get("font_size", 22)) * scale)),
                 resolve_path(style.get("font"), base_dir))
    pad_x, pad_y = round(13 * scale), round(8 * scale)
    max_box_width = round(canvas.width * float(style.get("max_width_ratio", 0.68)))
    text_width = max(40, max_box_width - pad_x * 2)
    lines = _wrap_text(draw, text, font, text_width)
    if len(lines) > 2:
        raise ValueError(
            f"Subtitle bubble text exceeds two lines at {canvas.width}px: {text!r}"
        )

    # Keep the same two-line bubble geometry and font size for every cue.
    # One-line captions are vertically centered inside the same fixed bubble.
    line_height = font.getbbox("Ag")[3] - font.getbbox("Ag")[1] + round(2 * scale)
    gap = round(3 * scale)
    box_width = max_box_width
    box_height = 2 * line_height + gap + 2 * pad_y
    margin = round(18 * scale)
    if character_bbox:
        left, top_char, right, bottom_char = character_bbox
        center_x = (left + right) // 2
        box_left = max(margin, min(canvas.width - margin - box_width,
                                   center_x - box_width // 2))
        box_top = top_char - box_height - round(22 * scale)
        if box_top < margin:
            box_top = bottom_char + round(22 * scale)
        if box_top + box_height > canvas.height - margin:
            box_top = max(margin, min(canvas.height - margin - box_height,
                                      top_char - box_height - round(22 * scale)))
    else:
        box_left = (canvas.width - box_width) // 2
        box_top = canvas.height - box_height - round(150 * scale)

    fill = tuple(style.get("fill", [250, 253, 255, 245]))
    outline = tuple(style.get("outline", [35, 125, 185, 255]))
    draw.rounded_rectangle((box_left, box_top, box_left + box_width, box_top + box_height),
                           radius=round(17 * scale), fill=fill, outline=outline,
                           width=max(1, round(2 * scale)))
    if character_bbox:
        tail_x = max(box_left + round(20 * scale),
                     min(box_left + box_width - round(20 * scale),
                         (character_bbox[0] + character_bbox[2]) // 2))
        tip_y = character_bbox[1] - round(8 * scale)
        if box_top + box_height < character_bbox[1]:
            draw.polygon([(tail_x - round(7 * scale), box_top + box_height - 1),
                          (tail_x + round(7 * scale), box_top + box_height - 1),
                          (tail_x, tip_y)], fill=fill)
            draw.line([(tail_x - round(7 * scale), box_top + box_height - 1),
                       (tail_x, tip_y),
                       (tail_x + round(7 * scale), box_top + box_height - 1)],
                      fill=outline, width=max(1, round(2 * scale)))

    text_height = len(lines) * line_height + max(0, len(lines) - 1) * gap
    y = box_top + pad_y + (2 * line_height + gap - text_height) // 2
    color = style.get("text_color", "#17324d")
    for line in lines:
        line_width = draw.textbbox((0, 0), line, font=font)[2]
        draw.text((box_left + (box_width - line_width) // 2, y),
                  line, font=font, fill=color)
        y += line_height + gap

def _character_transform(character: dict[str, Any], elapsed: float) -> tuple[float, float, float]:
    """Return smoothly interpolated normalized center (x, y) and scale."""
    base = (float(character.get("x", 0.5)), float(character.get("y", 0.58)),
            float(character.get("scale", 1)))
    keyframes = character.get("position_keyframes", [])
    if not keyframes:
        return base

    def values(frame: dict[str, Any]) -> tuple[float, float, float]:
        return (float(frame["x"]), float(frame["y"]),
                float(frame.get("scale", base[2])))

    if elapsed <= float(keyframes[0]["at"]):
        return values(keyframes[0])
    for start, end in zip(keyframes, keyframes[1:]):
        start_at, end_at = float(start["at"]), float(end["at"])
        if elapsed <= end_at:
            progress = min(1.0, max(0.0, (elapsed - start_at) / (end_at - start_at)))
            easing = end.get("easing", "ease_in_out")
            if easing == "ease_in":
                progress *= progress
            elif easing == "ease_out":
                progress = 1 - (1 - progress) * (1 - progress)
            elif easing == "ease_in_out":
                progress = progress * progress * (3 - 2 * progress)
            a, b = values(start), values(end)
            return tuple(left + (right - left) * progress for left, right in zip(a, b))
    return values(keyframes[-1])


def render_scene_frame(scene: dict[str, Any], elapsed: float, size: tuple[int, int],
                       base_dir: Path, subtitle: str | None = None,
                       animation_cache: dict[str, tuple[list[Image.Image], list[int]]] | None = None,
                       subtitle_style: dict[str, Any] | None = None) -> Image.Image:
    background = scene.get("background", "#101d35")
    if isinstance(background, str) and background.startswith("#"):
        canvas = Image.new("RGBA", size, background)
    else:
        bg_path = resolve_path(background, base_dir)
        if bg_path is None or not bg_path.is_file():
            raise FileNotFoundError(f"Background image not found: {bg_path}")
        with Image.open(bg_path) as image:
            canvas = _cover(image.convert("RGBA"), size)

    character = scene.get("character")
    character_bbox = None
    if character:
        cache = animation_cache if animation_cache is not None else {}
        if character.get("animation"):
            animation_path = resolve_path(character["animation"], base_dir)
            layout_path = resolve_path(character.get("layout", "../character/edubot/rig/layout.json"), base_dir)
            catalog_path = resolve_path(character.get("expression_catalog", "../character/edubot/rig/expressions.json"), base_dir)
            if not animation_path or not animation_path.is_file():
                raise FileNotFoundError(f"Rig animation not found: {animation_path}")
            if not layout_path or not layout_path.is_file():
                raise FileNotFoundError(f"Rig layout not found: {layout_path}")
            if not catalog_path or not catalog_path.is_file():
                raise FileNotFoundError(f"Expression catalog not found: {catalog_path}")
            catalog = json.loads(catalog_path.read_text(encoding="utf-8")).get("expressions", {})
            active_expression = character.get("expression")
            for event in character.get("expression_events", []):
                if elapsed >= float(event["at"]):
                    active_expression = event["expression"]
                else:
                    break
            if active_expression is not None and active_expression not in catalog:
                raise ValueError(f"Unknown EduBot expression {active_expression!r}; available: {', '.join(sorted(catalog))}")
            expression_key = active_expression or "__default__"
            key = ("rig", str(animation_path), str(layout_path), str(catalog_path), expression_key)
            if key not in cache:
                layout = json.loads(layout_path.read_text(encoding="utf-8"))
                animation = json.loads(animation_path.read_text(encoding="utf-8"))
                frames = render_animation(layout, animation, layout_path.parent.parent / "processed",
                                          catalog.get(active_expression) if active_expression else None)
                cache[key] = (frames, max(1, round(1000 / int(animation.get("fps", 24)))))
            frames, frame_duration = cache[key]
            frame = frames[int(elapsed * 1000 / frame_duration) % len(frames)]
        else:
            asset = resolve_path(character.get("asset"), base_dir)
            if asset is None:
                raise ValueError("character.asset or character.animation is required")
            key = ("gif", str(asset))
            if key not in cache:
                cache[key] = _load_gif_frames(asset)
            frames, durations = cache[key]
            total_ms = sum(durations)
            position_ms = int(elapsed * 1000) % total_ms
            cursor = 0
            frame = frames[0]
            for candidate, duration in zip(frames, durations):
                if position_ms < cursor + duration:
                    frame = candidate
                    break
                cursor += duration
        center_x, center_y, scale = _character_transform(character, elapsed)
        target = (max(1, round(frame.width * scale)), max(1, round(frame.height * scale)))
        frame = frame.resize(target, Image.Resampling.LANCZOS)
        opacity = float(character.get("opacity", 1))
        if opacity < 1:
            alpha = frame.getchannel("A").point(lambda value: round(value * opacity))
            frame.putalpha(alpha)
        x = round(center_x * size[0] - frame.width / 2)
        y = round(center_y * size[1] - frame.height / 2)
        canvas.alpha_composite(frame, (x, y))
        character_bbox = (x, y, x + frame.width, y + frame.height)

    base_dir = Path(base_dir)
    _draw_text(canvas, scene.get("title", {}), base_dir, 72)
    _draw_text(canvas, scene.get("text", {}), base_dir, 42)
    if subtitle:
        _draw_subtitle(canvas, subtitle, base_dir, character_bbox, subtitle_style)
    return canvas.convert("RGB")


def _subtitle_at(cues: list[dict[str, Any]], timestamp: float) -> str | None:
    return next((cue["text"] for cue in cues if cue["start"] <= timestamp < cue["end"]), None)


def _probe_media(ffprobe: str, path: Path) -> dict[str, Any]:
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels",
         "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    )
    return json.loads(result.stdout)


def _validate_project_inputs(config: dict[str, Any], base_dir: Path,
                             ffmpeg: str, ffprobe: str) -> tuple[float, Path | None, Path | None]:
    scenes = config["scenes"]
    audio = config.get("audio", {})
    tail_silence = float(audio.get("tail_silence", 0))
    total_duration = sum(float(scene["duration"]) for scene in scenes) + tail_silence
    narration = resolve_path(audio.get("narration"), base_dir)
    music = resolve_path(audio.get("music"), base_dir)
    subtitles = resolve_path(config.get("subtitles"), base_dir)

    for label, path in (("Narration", narration), ("Music", music), ("Subtitle", subtitles)):
        if path and not path.is_file():
            raise FileNotFoundError(f"{label} file not found: {path}")

    for index, scene in enumerate(scenes, 1):
        background = scene.get("background")
        if isinstance(background, str) and not background.startswith("#"):
            path = resolve_path(background, base_dir)
            if path is None or not path.is_file():
                raise FileNotFoundError(f"Scene {index} background not found: {path}")
        character = scene.get("character", {})
        if character.get("animation"):
            for key, default in (
                ("animation", None),
                ("layout", "../character/edubot/rig/layout.json"),
                ("expression_catalog", "../character/edubot/rig/expressions.json"),
            ):
                path = resolve_path(character.get(key, default), base_dir)
                if path is None or not path.is_file():
                    raise FileNotFoundError(f"Scene {index} {key} not found: {path}")
        elif character.get("asset"):
            path = resolve_path(character["asset"], base_dir)
            if path is None or not path.is_file():
                raise FileNotFoundError(f"Scene {index} character asset not found: {path}")

    if narration:
        probe = _probe_media(ffprobe, narration)
        audio_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
        if not audio_streams:
            raise ValueError(f"Narration has no audio stream: {narration}")
        source_duration = float(probe.get("format", {}).get("duration", 0))
        tolerance = max(0.25, 2 / int(config.get("video", {}).get("fps", 30)))
        # Tail silence extends the video after narration; it is added during muxing.
        required_narration_duration = total_duration - tail_silence
        if source_duration + tolerance < required_narration_duration:
            raise ValueError(
                f"Narration is shorter than the scene timeline "
                f"({source_duration:.3f}s vs {total_duration:.3f}s). "
                "Fix scene durations or provide the complete narration."
            )
    return total_duration, narration, music


def render_video(config_path: Path, output: Path) -> None:
    config = load_config(config_path)
    base_dir = Path(config["_base_dir"])
    video = config.get("video", {})
    width, height, fps = int(video.get("width", 1080)), int(video.get("height", 1920)), int(video.get("fps", 30))
    if width % 2 or height % 2:
        raise ValueError("H.264 yuv420p output requires even video dimensions")
    size = (width, height)
    scenes = config["scenes"]
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg and FFprobe are required. Install FFmpeg and ensure both are on PATH.")

    total_duration, narration, music = _validate_project_inputs(config, base_dir, ffmpeg, ffprobe)
    subtitles = resolve_path(config.get("subtitles"), base_dir)
    cues = parse_subtitles(subtitles)
    audio = config.get("audio", {})
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    cache: dict[Any, Any] = {}

    with tempfile.TemporaryDirectory(prefix="edubot_video_") as temp_dir:
        temp_root = Path(temp_dir)
        silent_path = temp_root / "silent.mp4"
        encoded_path = temp_root / "encoded.mp4"
        command = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
            "-an", "-c:v", "libx264", "-preset", str(video.get("preset", "slow")),
            "-crf", str(video.get("crf", 18)), "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(silent_path),
        ]
        process = subprocess.Popen(command, stdin=subprocess.PIPE)
        try:
            elapsed_before_scene = 0.0
            previous_frame_boundary = 0
            for scene_index, scene in enumerate(scenes):
                duration = float(scene["duration"])
                if scene_index == len(scenes) - 1:
                    duration += float(audio.get("tail_silence", 0))
                next_elapsed = elapsed_before_scene + duration
                next_frame_boundary = round(next_elapsed * fps)
                frame_count = next_frame_boundary - previous_frame_boundary
                if frame_count <= 0:
                    raise ValueError(f"Scene {scene_index + 1} is too short for {fps} FPS.")
                fade_duration = min(float(scene.get("fade_duration", 0.35)), duration / 2)
                for frame_index in range(frame_count):
                    local_time = frame_index / fps
                    timestamp = elapsed_before_scene + local_time
                    subtitle = _subtitle_at(cues, timestamp)
                    frame = render_scene_frame(
                        scene, local_time, size, base_dir, subtitle, cache,
                        config.get("subtitle_style"),
                    )
                    if scene.get("transition") == "fade" and fade_duration > 0:
                        fade_in = min(1.0, local_time / fade_duration)
                        fade_out = min(1.0, max(0.0, (duration - local_time) / fade_duration))
                        alpha = min(fade_in, fade_out)
                        if alpha < 1:
                            frame = Image.blend(Image.new("RGB", size, "black"), frame, alpha)
                    process.stdin.write(frame.tobytes())
                elapsed_before_scene = next_elapsed
                previous_frame_boundary = next_frame_boundary

            process.stdin.close()
            return_code = process.wait()
            if return_code:
                raise RuntimeError(f"FFmpeg video encoding failed with exit code {return_code}")
        except Exception:
            if process.stdin and not process.stdin.closed:
                process.stdin.close()
            process.wait()
            raise

        if narration or music:
            command = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(silent_path)]
            audio_inputs = [path for path in (narration, music) if path]
            for path in audio_inputs:
                command += ["-i", str(path)]

            filters, labels = [], []
            input_index = 1
            if narration:
                volume = float(audio.get("narration_volume", 1))
                narration_filter = f"volume={volume}"
                if audio.get("normalize", True):
                    narration_filter += ",loudnorm=I=-16:TP=-1.5:LRA=11"
                narration_filter += ",aresample=48000"
                tail_silence = float(audio.get("tail_silence", 0))
                if tail_silence > 0:
                    narration_filter += f",apad=pad_dur={tail_silence:.6f}"
                filters.append(f"[{input_index}:a]{narration_filter}[narration]")
                labels.append("[narration]")
                input_index += 1
            if music:
                volume = float(audio.get("music_volume", 0.18))
                filters.append(f"[{input_index}:a]volume={volume},aresample=48000[music]")
                labels.append("[music]")
            if len(labels) == 1:
                filters.append(f"{labels[0]}anull[aout]")
            else:
                filters.append(
                    "".join(labels) +
                    f"amix=inputs={len(labels)}:duration=longest:dropout_transition=2[aout]"
                )
            command += [
                "-filter_complex", ";".join(filters),
                "-map", "0:v:0", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac",
                "-b:a", str(audio.get("bitrate", "192k")),
                "-ar", "48000", "-ac", "2",
                "-t", f"{total_duration:.6f}",
                "-movflags", "+faststart",
                "-metadata", f"title={config.get('metadata', {}).get('title', 'TahuBot Short')}",
                "-metadata", f"comment={config.get('metadata', {}).get('comment', 'Rendered with TahuBot Shorts pipeline')}",
                str(encoded_path),
            ]
            subprocess.run(command, check=True)
        else:
            shutil.copy2(silent_path, encoded_path)

        # Verify the encoded deliverable before replacing the requested output.
        report = _probe_media(ffprobe, encoded_path)
        streams = report.get("streams", [])
        video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if not video_stream:
            raise RuntimeError("Final MP4 validation failed: video stream is missing.")
        if (video_stream.get("codec_name") != "h264"
                or video_stream.get("pix_fmt") != "yuv420p"
                or int(video_stream.get("width", 0)) != width
                or int(video_stream.get("height", 0)) != height):
            raise RuntimeError(f"Final MP4 has unexpected video properties: {video_stream}")
        if narration and not audio_stream:
            raise RuntimeError("Final MP4 validation failed: narration audio stream is missing.")
        if audio_stream and audio_stream.get("codec_name") != "aac":
            raise RuntimeError(f"Final MP4 audio is not AAC: {audio_stream}")
        encoded_duration = float(report.get("format", {}).get("duration", 0))
        if abs(encoded_duration - total_duration) > max(0.08, 2 / fps):
            raise RuntimeError(
                f"Final MP4 duration mismatch: {encoded_duration:.3f}s "
                f"(expected about {total_duration:.3f}s)."
            )
        shutil.move(str(encoded_path), output)

    print(f"Output: {output}")
    print(f"Resolution: {width}x{height} @ {fps} FPS")
    print(f"Duration: {total_duration:.3f}s")
    print("Video: H.264 / yuv420p / faststart")
    print("Audio: AAC / 48 kHz / loudness-normalized" if narration else "Audio: none")
    print("Validation: passed")

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    render_video(args.config.resolve(), args.output)


if __name__ == "__main__":
    main()
