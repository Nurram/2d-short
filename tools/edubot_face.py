#!/usr/bin/env python3
"""Compose interchangeable EduBot facial expressions from extracted sprite parts."""
from __future__ import annotations
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "assets/character/edubot"
COMPONENTS = BASE / "processed"

def compose_face(head: Image.Image, component_dir: Path, expression: dict | None) -> Image.Image:
    """Overlay a blank screen and selected features without changing rig geometry."""
    if expression is None:
        return head.copy()
    result = head.convert("RGBA").copy()
    screen_path = component_dir / "component_003.png"
    if not screen_path.is_file():
        raise FileNotFoundError(f"Missing blank face screen: {screen_path}")
    with Image.open(screen_path) as source:
        screen = source.convert("RGBA")
    sw = max(1, round(result.width * float(expression.get("screen_width", 0.72))))
    sh = max(1, round(result.height * float(expression.get("screen_height", 0.66))))
    screen = screen.resize((sw, sh), Image.Resampling.LANCZOS)
    sx = round((result.width - sw) / 2 + result.width * float(expression.get("screen_offset_x", 0)))
    sy = round((result.height - sh) / 2 + result.height * float(expression.get("screen_offset_y", 0)))
    result.alpha_composite(screen, (sx, sy))

    def add(filename: str, cx: float, cy: float, max_w: float, max_h: float) -> None:
        path = component_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing facial component: {path}")
        with Image.open(path) as source:
            part = source.convert("RGBA")
        factor = min(sw * max_w / part.width, sh * max_h / part.height)
        part = part.resize((max(1, round(part.width * factor)),
                            max(1, round(part.height * factor))), Image.Resampling.LANCZOS)
        result.alpha_composite(part, (round(sx + sw * cx - part.width / 2),
                                      round(sy + sh * cy - part.height / 2)))

    eyes = expression.get("eyes")
    if eyes:
        if not isinstance(eyes, list) or len(eyes) != 2:
            raise ValueError("expression.eyes must contain two component filenames")
        for filename, x in zip(eyes, expression.get("eye_x", [0.34, 0.66])):
            add(filename, float(x), float(expression.get("eye_y", 0.42)), 0.24, 0.42)
    if expression.get("mouth"):
        add(expression["mouth"], float(expression.get("mouth_x", 0.5)),
            float(expression.get("mouth_y", 0.76)), 0.34, 0.30)
    return result

def make_contact_sheet(component_dir: Path, output: Path) -> None:
    with Image.open(component_dir / "component_001.png") as source:
        head = source.convert("RGBA")
    eye_sets = [
        ("eyes A", ["component_015.png", "component_016.png"]),
        ("eyes B", ["component_017.png", "component_018.png"]),
    ]
    mouths = [f"component_{n:03d}.png" for n in range(19, 25)]
    tile_w, tile_h, label_h, gap, columns = 320, 250, 34, 16, 3
    entries = [("default (original face)", None)]
    for label, eyes in eye_sets:
        entries.extend((f"{label} + {mouth[:-4]}",
                        {"eyes": eyes, "mouth": mouth}) for mouth in mouths)
    rows = (len(entries) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * tile_w + (columns + 1) * gap,
        rows * (tile_h + label_h) + (rows + 1) * gap), "#e9eef5")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
    except OSError:
        font = ImageFont.load_default()
    for i, (label, spec) in enumerate(entries):
        row, col = divmod(i, columns)
        x, y = gap + col * (tile_w + gap), gap + row * (tile_h + label_h + gap)
        face = compose_face(head, component_dir, spec)
        scale = min(tile_w / face.width, tile_h / face.height)
        face = face.resize((round(face.width * scale), round(face.height * scale)),
                           Image.Resampling.LANCZOS)
        tile = Image.new("RGBA", (tile_w, tile_h), "white")
        tile.alpha_composite(face, ((tile_w - face.width) // 2, (tile_h - face.height) // 2))
        sheet.paste(tile.convert("RGB"), (x, y))
        draw.text((x + 4, y + tile_h + 5), label, fill="#17243a", font=font)
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    print(f"Contact sheet: {output}")

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path,
        default=BASE / "rig/facial_expression_contact_sheet.jpg")
    parser.add_argument("--components", type=Path, default=COMPONENTS)
    args = parser.parse_args()
    make_contact_sheet(args.components, args.preview)

if __name__ == "__main__":
    main()
