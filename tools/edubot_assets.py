#!/usr/bin/env python3
"""Extract transparent EduBot sprite components and write a rig manifest.

Usage:
  python tools/edubot_assets.py
  python tools/edubot_assets.py --input assets/character/edubot/sprite_sheet.png
  python tools/edubot_assets.py --min-area 80

The processor segments non-transparent pixels, crops connected components,
preserves their alpha channel, and records bounding boxes and suggested pivots.
It never modifies the source sprite sheet.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "assets/character/edubot/sprite_sheet.png"
DEFAULT_OUTPUT = ROOT / "assets/character/edubot/processed"


def connected_components(mask: np.ndarray):
    """Return 8-connected component boxes without requiring OpenCV."""
    height, width = mask.shape
    seen = np.zeros((height, width), dtype=np.uint8)
    components = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        stack = [(int(y), int(x))]
        seen[y, x] = 1
        min_x = max_x = int(x)
        min_y = max_y = int(y)
        area = 0
        while stack:
            cy, cx = stack.pop()
            area += 1
            min_x, max_x = min(min_x, cx), max(max_x, cx)
            min_y, max_y = min(min_y, cy), max(max_y, cy)
            y0, y1 = max(0, cy - 1), min(height, cy + 2)
            x0, x1 = max(0, cx - 1), min(width, cx + 2)
            for ny in range(y0, y1):
                for nx in range(x0, x1):
                    if mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = 1
                        stack.append((ny, nx))
        components.append((area, min_x, min_y, max_x + 1, max_y + 1))
    return components


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--min-area", type=int, default=100)
    parser.add_argument("--alpha-threshold", type=int, default=8)
    parser.add_argument("--padding", type=int, default=3)
    args = parser.parse_args()

    if not args.input.is_file():
        raise SystemExit(f"Sprite sheet not found: {args.input}")

    image = Image.open(args.input).convert("RGBA")
    rgba = np.asarray(image)
    alpha = rgba[:, :, 3]
    transparent_pixels = int(np.count_nonzero(alpha == 0))
    partial_pixels = int(np.count_nonzero((alpha > 0) & (alpha < 255)))
    if transparent_pixels == 0:
        raise SystemExit(
            "No fully transparent pixels detected. The source may not contain "
            "an alpha-transparent background; refusing to segment its background."
        )

    mask = alpha > args.alpha_threshold
    components = [c for c in connected_components(mask) if c[0] >= args.min_area]
    components.sort(key=lambda c: (c[2], c[1]))
    args.output.mkdir(parents=True, exist_ok=True)

    manifest = {
        "source": str(args.input.relative_to(ROOT)) if args.input.is_relative_to(ROOT) else str(args.input),
        "image_size": {"width": image.width, "height": image.height},
        "alpha": {
            "transparent_pixels": transparent_pixels,
            "partial_transparent_pixels": partial_pixels,
            "verified_transparent_background": True,
        },
        "component_count": len(components),
        "components": [],
        "notes": [
            "Components are alpha-connected regions, not semantic body-part labels.",
            "Review and rename files in the manifest before using them for a character rig.",
            "Touching/overlapping artwork may be extracted as one component.",
            "Suggested pivots are crop centers and must be adjusted for joints.",
        ],
    }

    for index, (area, x0, y0, x1, y1) in enumerate(components, start=1):
        pad = args.padding
        left, top = max(0, x0 - pad), max(0, y0 - pad)
        right, bottom = min(image.width, x1 + pad), min(image.height, y1 + pad)
        crop = image.crop((left, top, right, bottom))
        filename = f"component_{index:03d}.png"
        crop.save(args.output / filename, optimize=True)
        manifest["components"].append({
            "id": f"component_{index:03d}",
            "file": filename,
            "bbox": {"x": left, "y": top, "width": right-left, "height": bottom-top},
            "pivot": {"x": (right-left)/2, "y": (bottom-top)/2},
            "pixel_area": area,
        })

    manifest_path = args.output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Source: {args.input}")
    print(f"Size: {image.width}x{image.height}")
    print(f"Transparent pixels: {transparent_pixels:,}")
    print(f"Extracted components: {len(components)}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
