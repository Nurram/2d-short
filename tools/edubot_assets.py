#!/usr/bin/env python3
"""Extract clean RGBA EduBot sprite components and create a review preview.

Run:
  python tools/edubot_assets.py
  python tools/edubot_assets.py --input assets/character/edubot/sprite_sheet.png

The source sheet is never modified. Edge-connected neutral gray fringe pixels
are removed from each extracted component; interior artwork is preserved.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "assets/character/edubot/sprite_sheet.png"
DEFAULT_OUTPUT = ROOT / "assets/character/edubot/processed"


def connected_components(mask: np.ndarray):
    """Return 8-connected component boxes as (area, x0, y0, x1, y1)."""
    structure = np.ones((3, 3), dtype=np.uint8)
    labels, _ = ndimage.label(mask, structure=structure)
    components = []
    for slices in ndimage.find_objects(labels):
        if slices is None:
            continue
        ys, xs = slices
        area = int(np.count_nonzero(labels[ys, xs]))
        components.append((area, int(xs.start), int(ys.start),
                           int(xs.stop), int(ys.stop)))
    return components


def remove_edge_gray_fringe(
    image: Image.Image,
    chroma_threshold: int = 28,
    luma_min: int = 45,
    luma_max: int = 255,
    alpha_threshold: int = 8,
) -> tuple[Image.Image, int]:
    """Remove only neutral-gray pixels connected to the crop's outer border.

    Restricting removal to border-connected pixels protects neutral details
    enclosed by the character (e.g. white armor and highlights).
    """
    rgba = np.asarray(image.convert("RGBA")).copy()
    rgb = rgba[:, :, :3].astype(np.int16)
    alpha = rgba[:, :, 3]

    luma = rgb.mean(axis=2)
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    candidate = (
        (alpha > alpha_threshold)
        & (chroma <= chroma_threshold)
        & (luma >= luma_min)
        & (luma <= luma_max)
    )

    # Crops include transparent padding. Seed the flood fill from the outer
    # border and let it travel through transparent pixels as well as neutral
    # fringe candidates. The previous implementation seeded only candidate
    # pixels touching the crop border, so a 5px transparent padding isolated
    # every halo and made cleanup report zero removed pixels.
    traversable = (alpha <= alpha_threshold) | candidate
    border = np.zeros(candidate.shape, dtype=bool)
    border[0, :] = traversable[0, :]
    border[-1, :] = traversable[-1, :]
    border[:, 0] |= traversable[:, 0]
    border[:, -1] |= traversable[:, -1]

    structure = np.ones((3, 3), dtype=bool)
    reachable = ndimage.binary_propagation(
        border, structure=structure, mask=traversable
    )
    fringe = reachable & candidate
    removed = int(np.count_nonzero(fringe))
    rgba[fringe, 3] = 0
    return Image.fromarray(rgba, mode="RGBA"), removed


def make_preview(component_paths: list[Path], destination: Path) -> None:
    """Create a labeled contact sheet over a checkerboard transparency preview."""
    if not component_paths:
        return
    cell_w, cell_h, label_h = 240, 190, 28
    columns = 4
    rows = (len(component_paths) + columns - 1) // columns
    canvas = Image.new("RGB", (columns * cell_w, rows * (cell_h + label_h)), "#e7e7e7")
    draw = ImageDraw.Draw(canvas)
    tile = 12

    for index, path in enumerate(component_paths):
        image = Image.open(path).convert("RGBA")
        image.thumbnail((cell_w - 20, cell_h - 20), Image.Resampling.LANCZOS)
        x = (index % columns) * cell_w
        y = (index // columns) * (cell_h + label_h)
        for yy in range(y, y + cell_h, tile):
            for xx in range(x, x + cell_w, tile):
                color = "#f4f4f4" if ((xx // tile) + (yy // tile)) % 2 == 0 else "#cfcfcf"
                draw.rectangle((xx, yy, min(xx + tile, x + cell_w),
                                min(yy + tile, y + cell_h)), fill=color)
        px = x + (cell_w - image.width) // 2
        py = y + (cell_h - image.height) // 2
        canvas.paste(image, (px, py), image)
        draw.text((x + 8, y + cell_h + 6), path.stem, fill="#111111")

    canvas.save(destination, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--min-area", type=int, default=100)
    parser.add_argument("--alpha-threshold", type=int, default=8)
    parser.add_argument("--padding", type=int, default=5)
    parser.add_argument("--gray-chroma-threshold", type=int, default=28)
    parser.add_argument("--gray-luma-min", type=int, default=45)
    parser.add_argument("--gray-luma-max", type=int, default=255)
    parser.add_argument("--keep-gray-fringe", action="store_true",
                        help="Disable edge-connected neutral-gray cleanup.")
    args = parser.parse_args()

    source = args.input.expanduser().resolve()
    output = args.output.expanduser().resolve()
    if not source.is_file():
        raise SystemExit(f"Sprite sheet not found: {source}")

    image = Image.open(source).convert("RGBA")
    rgba = np.asarray(image)
    alpha = rgba[:, :, 3]
    transparent_pixels = int(np.count_nonzero(alpha == 0))
    partial_pixels = int(np.count_nonzero((alpha > 0) & (alpha < 255)))
    if transparent_pixels == 0:
        raise SystemExit(
            "No fully transparent pixels detected. Refusing to process a "
            "sheet without a verified transparent background."
        )

    mask = alpha > args.alpha_threshold
    components = [c for c in connected_components(mask) if c[0] >= args.min_area]
    components.sort(key=lambda c: (c[2], c[1]))
    output.mkdir(parents=True, exist_ok=True)

    manifest = {
        "source": str(source),
        "image_size": {"width": image.width, "height": image.height},
        "alpha": {
            "transparent_pixels": transparent_pixels,
            "partial_transparent_pixels": partial_pixels,
            "verified_transparent_background": True,
        },
        "cleanup": {
            "method": "border-connected neutral-gray removal",
            "enabled": not args.keep_gray_fringe,
            "removed_pixels": 0,
            "warning": "Review preview.png; adjust thresholds if any artwork edge is removed."
        },
        "component_count": len(components),
        "components": [],
        "notes": [
            "Components are alpha-connected regions, not semantic body-part labels.",
            "Touching/overlapping artwork may be extracted as one component.",
            "Pivots are crop centers and must be manually adjusted at joints.",
            "Preview uses a checkerboard to make remaining transparency visible."
        ],
    }

    component_paths = []
    total_removed = 0
    for index, (area, x0, y0, x1, y1) in enumerate(components, start=1):
        pad = args.padding
        left, top = max(0, x0 - pad), max(0, y0 - pad)
        right, bottom = min(image.width, x1 + pad), min(image.height, y1 + pad)
        crop = image.crop((left, top, right, bottom))
        removed = 0
        if not args.keep_gray_fringe:
            crop, removed = remove_edge_gray_fringe(
                crop,
                chroma_threshold=args.gray_chroma_threshold,
                luma_min=args.gray_luma_min,
                luma_max=args.gray_luma_max,
                alpha_threshold=args.alpha_threshold,
            )
        total_removed += removed
        filename = f"component_{index:03d}.png"
        path = output / filename
        crop.save(path, optimize=True)
        component_paths.append(path)
        manifest["components"].append({
            "id": f"component_{index:03d}",
            "file": filename,
            "bbox": {"x": left, "y": top, "width": right-left, "height": bottom-top},
            "pivot": {"x": (right-left)/2, "y": (bottom-top)/2},
            "pixel_area": area,
            "gray_fringe_pixels_removed": removed,
        })

    manifest["cleanup"]["removed_pixels"] = total_removed
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    make_preview(component_paths, output / "preview.png")

    print(f"Source: {source}")
    print(f"Size: {image.width}x{image.height}")
    print(f"Transparent pixels: {transparent_pixels:,}")
    print(f"Extracted components: {len(components)}")
    print(f"Gray fringe pixels removed: {total_removed:,}")
    print(f"Preview: {output / 'preview.png'}")
    print(f"Manifest: {output / 'manifest.json'}")


if __name__ == "__main__":
    main()
