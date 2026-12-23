#!/usr/bin/env python3
"""Generate a repeatable visual stress test for the EduBot 2D rig.

Outputs:
- rig_stress_contact_sheet.png: labeled thumbnails of every stress pose
- rig_stress_part_1.jpg ... rig_stress_part_4.jpg: four distinct 12-pose review sheets
- rig_stress.gif: looping animation of the same poses
- rig_stress_report.json: frame bounds, alpha coverage, clipping indicators

Automatic checks can flag canvas clipping and suspicious bounds changes. They
cannot reliably decide whether two illustrated joints look naturally attached;
review the contact sheet at full size for that.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
# Ensure repository-root imports work when this file is executed directly.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
BASE = ROOT / "assets/character/edubot"
DEFAULT_LAYOUT = BASE / "rig/layout.json"
DEFAULT_OUTPUT = BASE / "rig/stress_test"


def build_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = [{"name": "00 neutral", "pose": {}}]
    for label, joint, angles in [
        ("left_shoulder", "left_upper_arm", [-40, -20, 20, 40]),
        ("right_shoulder", "right_upper_arm", [-40, -20, 20, 40]),
        ("left_elbow", "left_forearm", [-65, -35, 35, 65]),
        ("right_elbow", "right_forearm", [-65, -35, 35, 65]),
        ("left_wrist", "left_hand", [-45, -25, 25, 45]),
        ("right_wrist", "right_hand", [-45, -25, 25, 45]),
        ("left_hip", "left_upper_leg", [-30, -15, 15, 30]),
        ("right_hip", "right_upper_leg", [-30, -15, 15, 30]),
        ("left_knee", "left_lower_leg_foot", [-45, -25, 25, 45]),
        ("right_knee", "right_lower_leg_foot", [-45, -25, 25, 45]),
    ]:
        for angle in angles:
            sign = "+" if angle > 0 else ""
            cases.append({
                "name": f"{label} {sign}{angle}deg",
                "pose": {joint: angle},
            })

    cases.extend([
        {"name": "both arms raised", "pose": {
            "left_upper_arm": -35, "right_upper_arm": 35,
            "left_forearm": -30, "right_forearm": 30,
            "left_hand": -15, "right_hand": 15}},
        {"name": "both arms lowered", "pose": {
            "left_upper_arm": 35, "right_upper_arm": -35,
            "left_forearm": 30, "right_forearm": -30}},
        {"name": "left arm full chain", "pose": {
            "left_upper_arm": -35, "left_forearm": -55, "left_hand": 30}},
        {"name": "right arm full chain", "pose": {
            "right_upper_arm": 35, "right_forearm": 55, "right_hand": -30}},
        {"name": "walking stride A", "pose": {
            "left_upper_leg": -25, "right_upper_leg": 25,
            "left_lower_leg_foot": 35, "right_lower_leg_foot": -15,
            "left_upper_arm": 18, "right_upper_arm": -18}},
        {"name": "walking stride B", "pose": {
            "left_upper_leg": 25, "right_upper_leg": -25,
            "left_lower_leg_foot": -15, "right_lower_leg_foot": 35,
            "left_upper_arm": -18, "right_upper_arm": 18}},
        {"name": "combined max pose", "pose": {
            "left_upper_arm": -40, "right_upper_arm": 40,
            "left_forearm": -65, "right_forearm": 65,
            "left_hand": -35, "right_hand": 35,
            "left_upper_leg": -30, "right_upper_leg": 30,
            "left_lower_leg_foot": -45, "right_lower_leg_foot": 45}},
    ])
    return cases


def render_pose(layout: dict, component_dir: Path, pose: dict[str, float]) -> Image.Image:
    # Import the production renderer so the stress test exercises the same rig.
    from tools.edubot_motion import render_frame
    return render_frame(layout, component_dir, pose)


def inspect_frame(image: Image.Image) -> dict[str, Any]:
    alpha = image.getchannel("A")
    bbox = alpha.getbbox()
    if bbox is None:
        return {"bbox": None, "alpha_pixels": 0, "clipped_edges": [], "coverage": 0.0}
    width, height = image.size
    edges = []
    if alpha.crop((0, 0, width, 1)).getbbox():
        edges.append("top")
    if alpha.crop((0, height - 1, width, height)).getbbox():
        edges.append("bottom")
    if alpha.crop((0, 0, 1, height)).getbbox():
        edges.append("left")
    if alpha.crop((width - 1, 0, width, height)).getbbox():
        edges.append("right")
    pixels = sum(1 for value in alpha.get_flattened_data() if value > 0)
    return {
        "bbox": list(bbox),
        "alpha_pixels": pixels,
        "clipped_edges": edges,
        "coverage": round(pixels / (width * height), 5),
    }


def make_contact_sheet(frames: list[tuple[str, Image.Image]], output: Path,
                       columns: int = 4, scale: int = 1) -> None:
    frame_w, frame_h = frames[0][1].size
    cell_w, cell_h = frame_w * scale, frame_h * scale
    label_h, gap = 30, 12
    rows = (len(frames) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * cell_w + (columns + 1) * gap,
                              rows * (cell_h + label_h) + (rows + 1) * gap),
                      "#e8e8e8")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    for index, (label, frame) in enumerate(frames):
        row, col = divmod(index, columns)
        x, y = gap + col * (cell_w + gap), gap + row * (cell_h + label_h + gap)
        checker = Image.new("RGBA", frame.size, "#eeeeee")
        checker_draw = ImageDraw.Draw(checker)
        tile = 16
        for yy in range(0, frame.height, tile):
            for xx in range(0, frame.width, tile):
                if (xx // tile + yy // tile) % 2:
                    checker_draw.rectangle((xx, yy, xx + tile - 1, yy + tile - 1), fill="#c9c9c9")
        checker.alpha_composite(frame)
        if scale != 1:
            checker = checker.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        sheet.paste(checker.convert("RGB"), (x, y + label_h))
        draw.text((x + 4, y + 5), label[:72], fill="#111111", font=font)
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, optimize=True)


def run(layout_path: Path = DEFAULT_LAYOUT, component_dir: Path = BASE / "processed",
        output_dir: Path = DEFAULT_OUTPUT, columns: int = 4) -> dict[str, Any]:
    layout = json.loads(layout_path.read_text(encoding="utf-8"))
    cases = build_cases()
    frames: list[tuple[str, Image.Image]] = []
    report_frames = []
    for case in cases:
        frame = render_pose(layout, component_dir, case["pose"])
        frames.append((case["name"], frame))
        report_frames.append({
            "name": case["name"],
            "pose": case["pose"],
            **inspect_frame(frame),
        })

    output_dir.mkdir(parents=True, exist_ok=True)
    sheet_path = output_dir / "rig_stress_contact_sheet.png"
    gif_path = output_dir / "rig_stress.gif"
    report_path = output_dir / "rig_stress_report.json"
    make_contact_sheet(frames, sheet_path, columns=columns)

    # Split the ordered cases into four balanced, non-overlapping review sheets.
    # With the current 48-case suite, each sheet contains exactly 12 poses.
    part_paths: list[Path] = []
    for part_index in range(4):
        start = part_index * len(frames) // 4
        end = (part_index + 1) * len(frames) // 4
        part_path = output_dir / f"rig_stress_part_{part_index + 1}.jpg"
        make_contact_sheet(frames[start:end], part_path, columns=4)
        part_paths.append(part_path)

    frames[0][1].save(
        gif_path, save_all=True, append_images=[f for _, f in frames[1:]],
        duration=350, loop=0, disposal=2, optimize=True,
    )
    clipped = [f["name"] for f in report_frames if f["clipped_edges"]]
    def display_path(path: Path) -> str:
        """Use a repository-relative path when possible, otherwise an absolute path."""
        try:
            return str(path.resolve().relative_to(ROOT.resolve()))
        except ValueError:
            return str(path.resolve())

    report = {
        "canvas": layout["canvas"],
        "case_count": len(cases),
        "automatic_checks": {
            "frames_touching_canvas_edges": clipped,
            "clipping_detected": bool(clipped),
            "note": "No edge clipping is a useful check, not proof of correct joints. Inspect the contact sheet for gaps, overlaps and unnatural articulation."
        },
        "outputs": {
            "contact_sheet": display_path(sheet_path),
            "gif": display_path(gif_path),
            "report": display_path(report_path),
            "review_parts": [display_path(path) for path in part_paths],
        },
        "review_parts": [
            {
                "file": path.name,
                "first_pose": frames[index * len(frames) // 4][0],
                "last_pose": frames[(index + 1) * len(frames) // 4 - 1][0],
                "pose_count": (index + 1) * len(frames) // 4 - index * len(frames) // 4,
            }
            for index, path in enumerate(part_paths)
        ],
        "frames": report_frames,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Stress cases: {len(cases)}")
    print(f"Contact sheet: {sheet_path}")
    for part_path in part_paths:
        print(f"Review part: {part_path}")
    print(f"GIF: {gif_path}")
    print(f"Report: {report_path}")
    print(f"Canvas-edge clipping: {'DETECTED' if clipped else 'not detected'}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", type=Path, default=DEFAULT_LAYOUT)
    parser.add_argument("--components", type=Path, default=BASE / "processed")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--columns", type=int, default=4)
    args = parser.parse_args()
    if args.columns < 1:
        parser.error("--columns must be >= 1")
    run(args.layout, args.components, args.output_dir, args.columns)


if __name__ == "__main__":
    main()
