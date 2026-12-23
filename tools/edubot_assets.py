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
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "assets/character/edubot/sprite_sheet.png"
DEFAULT_OUTPUT = ROOT / "assets/character/edubot/processed"


def connected_components(mask: np.ndarray):
    """Return 8-connected component boxes using SciPy's optimized labeler."""
    structure = np.ones((3, 3), dtype=np.uint8)
    labels, count = ndimage.label(mask, structure=structure)
    objects = ndimage.find_objects(labels)
    components = []
    for label_id, slices in enumerate(objects, start=1):
        if slices is None:
            continue
        y_slice, x_slice = slices
        area = int(np.count_nonzero(labels[y_slice, x_slice] == label_id))
        components.append((
            area,
            int(x_slice.start),
            int(y_slice.start),
            int(x_slice.stop),
            int(y_slice.stop),
        ))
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
