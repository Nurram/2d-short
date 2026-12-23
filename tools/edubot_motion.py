#!/usr/bin/env python3
"""Render simple EduBot keyframe poses and animated GIF previews.

This is a 2D pivot-rotation prototype. Each part rotates around a calibrated
canvas anchor; it is not yet a hierarchical IK/mesh rig.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "assets/character/edubot"
LAYOUT = BASE / "rig/layout.json"
COMPONENTS = BASE / "processed"
DEFAULT_ANIMATION = BASE / "rig/animations/wave.json"


def render_frame(layout: dict, component_dir: Path, pose: dict[str, float]) -> Image.Image:
    size = (layout["canvas"]["width"], layout["canvas"]["height"])
    anchors = {a["name"]: (a["x"], a["y"]) for a in layout.get("anchors", [])}
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))

    for layer in layout["layers"]:
        part_path = component_dir / layer["file"]
        if not part_path.is_file():
            raise FileNotFoundError(f"Missing component: {part_path}")
        part = Image.open(part_path).convert("RGBA")
        part.thumbnail((layer["width"], layer["height"]), Image.Resampling.LANCZOS)
        x = round(layer["center_x"] - part.width / 2)
        y = round(layer["center_y"] - part.height / 2)

        layer_canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        layer_canvas.alpha_composite(part, (x, y))

        angle = float(pose.get(layer["name"], 0))
        pivot_name = layer.get("pivot")
        if angle and pivot_name:
            if pivot_name not in anchors:
                raise ValueError(f"Unknown pivot anchor {pivot_name!r} for {layer['name']}")
            layer_canvas = layer_canvas.rotate(
                angle,
                resample=Image.Resampling.BICUBIC,
                center=anchors[pivot_name],
            )
        canvas.alpha_composite(layer_canvas)

    return canvas


def render_animation(layout: dict, animation: dict, component_dir: Path) -> list[Image.Image]:
    frames = animation.get("frames", [])
    if not frames:
        raise ValueError("Animation must contain at least one frame")
    return [render_frame(layout, component_dir, frame.get("pose", {})) for frame in frames]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", type=Path, default=LAYOUT)
    parser.add_argument("--animation", type=Path, default=DEFAULT_ANIMATION)
    parser.add_argument("--output", type=Path, default=BASE / "rig/animation_preview.gif")
    parser.add_argument("--duration", type=int, default=120)
    args = parser.parse_args()

    layout = json.loads(args.layout.read_text(encoding="utf-8"))
    animation = json.loads(args.animation.read_text(encoding="utf-8"))
    frames = render_animation(layout, animation, COMPONENTS)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        args.output,
        save_all=True,
        append_images=frames[1:],
        duration=args.duration,
        loop=0,
        disposal=2,
        optimize=True,
    )
    print(f"Animation: {animation.get('name', 'unnamed')}")
    print(f"Frames: {len(frames)}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
