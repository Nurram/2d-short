#!/usr/bin/env python3
"""Validate the semantic EduBot rig mapping against extracted sprite files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RIG = ROOT / "assets/character/edubot/rig/rig.json"


def validate_rig(rig_path: Path) -> list[str]:
    errors = []
    rig = json.loads(rig_path.read_text(encoding="utf-8"))
    base = rig_path.parent.parent
    manifest_path = base / "processed/manifest.json"

    if not manifest_path.is_file():
        return [f"Missing source manifest: {manifest_path}"]

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    available = {item["file"] for item in manifest.get("components", [])}

    for part_name, part in rig.get("parts", {}).items():
        component = part.get("component")
        if component not in available:
            errors.append(f"{part_name}: {component!r} is absent from manifest")
            continue
        asset_path = base / "processed" / component
        if not asset_path.is_file():
            errors.append(f"{part_name}: missing asset file {asset_path}")
        pivot = part.get("pivot", {})
        for axis in ("x", "y"):
            value = pivot.get(axis)
            if not isinstance(value, (int, float)) or not 0 <= value <= 1:
                errors.append(f"{part_name}: pivot.{axis} must be between 0 and 1")

    for group_name, filenames in rig.get("facial_overlays", {}).items():
        for filename in filenames:
            if filename not in available:
                errors.append(f"{group_name}: {filename!r} is absent from manifest")
            elif not (base / "processed" / filename).is_file():
                errors.append(f"{group_name}: missing asset file {filename}")

    canvas = rig.get("calibration", {}).get("canvas", {})
    if not all(isinstance(canvas.get(k), int) and canvas[k] > 0 for k in ("width", "height")):
        errors.append("calibration.canvas must contain positive integer width and height")

    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rig", type=Path, default=DEFAULT_RIG)
    args = parser.parse_args()
    errors = validate_rig(args.rig)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    print("EduBot rig manifest: OK")
    print("All mapped components and facial overlays exist.")
    print("Note: geometric anchor calibration is still required before animation.")


if __name__ == "__main__":
    main()
