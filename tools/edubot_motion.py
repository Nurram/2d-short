#!/usr/bin/env python3
"""Render hierarchical EduBot pivot animations and GIF previews.

Each child inherits the rotations of its parent chain. This keeps forearms and
hands attached while upper arms move, and lower legs attached while thighs move.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

try:
    from tools.edubot_face import compose_face
except ModuleNotFoundError:  # Support direct execution as `python tools/edubot_motion.py`.
    from edubot_face import compose_face

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "assets/character/edubot"
LAYOUT = BASE / "rig/layout.json"
COMPONENTS = BASE / "processed"
DEFAULT_ANIMATION = BASE / "rig/animations/wave.json"


def _layer_map(layout: dict) -> dict[str, dict]:
    return {layer["name"]: layer for layer in layout["layers"]}


def _rotation_chain(name: str, layers: dict[str, dict]) -> list[str]:
    """Return this layer and its ancestors, from child toward root."""
    chain = []
    seen = set()
    current = name
    while current:
        if current in seen:
            raise ValueError(f"Hierarchy cycle detected at {current!r}")
        if current not in layers:
            raise ValueError(f"Unknown parent/layer {current!r}")
        seen.add(current)
        chain.append(current)
        current = layers[current].get("parent")
    return chain


def _rotate_full_canvas(image: Image.Image, angle: float, pivot: tuple[int, int]) -> Image.Image:
    if not angle:
        return image
    return image.rotate(
        angle,
        resample=Image.Resampling.BICUBIC,
        center=pivot,
        expand=False,
    )


def render_frame(layout: dict, component_dir: Path, pose: dict[str, float],
                 expression: dict | None = None) -> Image.Image:
    size = (layout["canvas"]["width"], layout["canvas"]["height"])
    offset_x = int(layout["canvas"].get("offset_x", 0))
    anchors = {a["name"]: (a["x"] + offset_x, a["y"]) for a in layout.get("anchors", [])}
    layers = _layer_map(layout)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))

    unknown_pose_layers = set(pose) - set(layers)
    if unknown_pose_layers:
        raise ValueError(f"Pose references unknown layers: {sorted(unknown_pose_layers)}")

    for layer in layout["layers"]:
        path = component_dir / layer["file"]
        if not path.is_file():
            raise FileNotFoundError(f"Missing component: {path}")
        part = Image.open(path).convert("RGBA")
        part.thumbnail((layer["width"], layer["height"]), Image.Resampling.LANCZOS)
        if layer["name"] == "head":
            part = compose_face(part, component_dir, expression)
        x = round(layer["center_x"] + offset_x - part.width / 2)
        y = round(layer["center_y"] - part.height / 2)
        layer_canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        layer_canvas.alpha_composite(part, (x, y))

        # Apply the local joint rotation first, then each ancestor's rotation.
        # This composes child -> parent transforms while retaining the neutral
        # calibrated canvas-space joint anchors.
        for chain_name in _rotation_chain(layer["name"], layers):
            angle = float(pose.get(chain_name, 0))
            pivot_name = layers[chain_name].get("pivot")
            if angle and pivot_name:
                if pivot_name not in anchors:
                    raise ValueError(
                        f"Unknown pivot anchor {pivot_name!r} for {chain_name}"
                    )
                layer_canvas = _rotate_full_canvas(
                    layer_canvas, angle, anchors[pivot_name]
                )
        canvas.alpha_composite(layer_canvas)

    return canvas


def _interpolate_pose(start: dict[str, float], end: dict[str, float],
                      progress: float) -> dict[str, float]:
    """Interpolate joint angles with smoothstep easing and neutral defaults."""
    eased = progress * progress * (3 - 2 * progress)
    joints = set(start) | set(end)
    return {
        joint: float(start.get(joint, 0)) +
               (float(end.get(joint, 0)) - float(start.get(joint, 0))) * eased
        for joint in joints
    }


def render_animation(layout: dict, animation: dict, component_dir: Path,
                     expression: dict | None = None) -> list[Image.Image]:
    """Render interpolated keyframes; looped animations blend back to their first pose."""
    keyframes = animation.get("frames", [])
    if not keyframes:
        raise ValueError("Animation must contain at least one frame")
    steps = int(animation.get("transition_steps", 1))
    if steps < 1:
        raise ValueError("transition_steps must be >= 1")
    loop = bool(animation.get("loop", True))
    poses = [frame.get("pose", {}) for frame in keyframes]
    if len(poses) == 1:
        return [render_frame(layout, component_dir, poses[0], expression)]

    frames: list[Image.Image] = []
    segment_count = len(poses) if loop else len(poses) - 1
    for index in range(segment_count):
        start = poses[index]
        next_index = (index + 1) % len(poses)
        end = poses[next_index]
        for step in range(steps):
            pose = _interpolate_pose(start, end, step / steps)
            frames.append(render_frame(layout, component_dir, pose, expression))

        # Hold the destination keyframe briefly when the gesture needs a
        # readable beat (e.g. the raised hand before waving). The hold belongs
        # to the destination frame, not the pose being moved away from.
        hold_steps = int(keyframes[next_index].get("hold_steps", 0))
        if hold_steps < 0:
            raise ValueError("hold_steps must be >= 0")
        if hold_steps:
            held_frame = render_frame(layout, component_dir, end, expression)
            frames.extend([held_frame.copy() for _ in range(hold_steps)])

    if not loop:
        frames.append(render_frame(layout, component_dir, poses[-1], expression))
    return frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", type=Path, default=LAYOUT)
    parser.add_argument("--animation", type=Path, default=DEFAULT_ANIMATION)
    parser.add_argument("--output", type=Path, default=BASE / "rig/animation_preview.gif")
    parser.add_argument("--expression", type=str, default=None,
                        help="Expression preset key from rig/expressions.json")
    parser.add_argument("--duration", type=int, default=None,
                        help="Frame duration in ms (default: derived from animation fps)")
    args = parser.parse_args()

    layout = json.loads(args.layout.read_text(encoding="utf-8"))
    animation = json.loads(args.animation.read_text(encoding="utf-8"))
    expression = None
    if args.expression:
        catalog_path = BASE / "rig/expressions.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))["expressions"]
        if args.expression not in catalog:
            raise ValueError(f"Unknown expression {args.expression!r}; choose from: {', '.join(sorted(catalog))}")
        expression = catalog[args.expression]
    frames = render_animation(layout, animation, COMPONENTS, expression)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    duration = args.duration or max(1, round(1000 / int(animation.get("fps", 24))))
    frames[0].save(
        args.output,
        save_all=True,
        append_images=frames[1:],
        duration=duration,
        loop=0,
        disposal=2,
        optimize=True,
    )
    print(f"Animation: {animation.get('name', 'unnamed')}")
    print(f"Frames: {len(frames)}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
