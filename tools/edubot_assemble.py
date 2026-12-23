#!/usr/bin/env python3
"""Assemble a neutral EduBot preview from extracted RGBA components.

Run from repository root:
  python tools/edubot_assemble.py
  python tools/edubot_assemble.py --show-pivots

This creates assembly.png (transparent) and assembly_preview.png (checkerboard).
The layout is a first-fit calibration, not a final production rig.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "assets/character/edubot"
DEFAULT_LAYOUT = BASE / "rig/layout.json"


def load_layout(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    width, height = data["canvas"]["width"], data["canvas"]["height"]
    if width <= 0 or height <= 0:
        raise ValueError("Canvas dimensions must be positive")
    for item in data["layers"]:
        if not item.get("file"):
            raise ValueError("Every layer needs a component file")
        if item["width"] <= 0 or item["height"] <= 0:
            raise ValueError(f"Invalid target size for {item['name']}")
    return data


def assemble(layout: dict, component_dir: Path, show_pivots: bool = False) -> Image.Image:
    canvas = Image.new(
        "RGBA",
        (layout["canvas"]["width"], layout["canvas"]["height"]),
        (0, 0, 0, 0),
    )
    for layer in layout["layers"]:
        path = component_dir / layer["file"]
        if not path.is_file():
            raise FileNotFoundError(f"Missing component for {layer['name']}: {path}")
        part = Image.open(path).convert("RGBA")
        part.thumbnail((layer["width"], layer["height"]), Image.Resampling.LANCZOS)
        # Place by visual center. This neutral assembly is for fit calibration;
        # joint pivots are calibrated separately in rig.json.
        x = round(layer["center_x"] - part.width / 2)
        y = round(layer["center_y"] - part.height / 2)
        canvas.alpha_composite(part, (x, y))

    if show_pivots:
        draw = ImageDraw.Draw(canvas)
        for anchor in layout.get("anchors", []):
            x, y = anchor["x"], anchor["y"]
            draw.line((x - 7, y, x + 7, y), fill=(255, 40, 40, 255), width=2)
            draw.line((x, y - 7, x, y + 7), fill=(255, 40, 40, 255), width=2)
            draw.text((x + 8, y - 8), anchor["name"], fill=(255, 40, 40, 255))
    return canvas


def checkerboard(image: Image.Image, tile: int = 16) -> Image.Image:
    background = Image.new("RGBA", image.size, "#eeeeee")
    draw = ImageDraw.Draw(background)
    for y in range(0, image.height, tile):
        for x in range(0, image.width, tile):
            if ((x // tile) + (y // tile)) % 2:
                draw.rectangle((x, y, x + tile - 1, y + tile - 1), fill="#c9c9c9")
    background.alpha_composite(image)
    return background.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", type=Path, default=DEFAULT_LAYOUT)
    parser.add_argument("--output-dir", type=Path, default=BASE / "rig")
    parser.add_argument("--show-pivots", action="store_true")
    args = parser.parse_args()

    layout = load_layout(args.layout)
    component_dir = BASE / "processed"
    image = assemble(layout, component_dir, args.show_pivots)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    image.save(args.output_dir / "assembly.png", optimize=True)
    checkerboard(image).save(args.output_dir / "assembly_preview.png", optimize=True)
    print(f"Layers assembled: {len(layout['layers'])}")
    print(f"Canvas: {image.width}x{image.height}")
    print(f"Transparent output: {args.output_dir / 'assembly.png'}")
    print(f"Review preview: {args.output_dir / 'assembly_preview.png'}")


if __name__ == "__main__":
    main()
