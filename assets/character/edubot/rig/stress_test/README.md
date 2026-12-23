# EduBot Rig Stress Test

Run from the repository root:

```bash
python tools/edubot_rig_stress_test.py
python -m unittest discover -s tests -p 'test_edubot_rig_stress_test.py' -v
```

Generated files are written to `assets/character/edubot/rig/stress_test/`:

- `rig_stress_contact_sheet.png`: complete labeled contact sheet of all 48 poses.
- `rig_stress_part_1.jpg` through `rig_stress_part_4.jpg`: four separate, non-overlapping review sheets with 12 poses each, in the same order as the full sheet. Use these JPGs for detailed visual review.
- `rig_stress.gif`: the same test sequence animated as a looping GIF.
- `rig_stress_report.json`: per-pose alpha bounds, alpha pixel count, coverage and canvas-edge clipping flags.

The tool uses the production `tools.edubot_motion.render_frame` implementation, so it tests the actual current layout and renderer. It does not modify `layout.json` or any rig coordinates.

## Review checklist

Inspect every contact-sheet cell for:
1. Gaps at shoulder, elbow, wrist, hip and knee.
2. Forearm/hand and lower-leg pieces separating from their parent.
3. Unnatural overlaps or incorrect front/back order.
4. Body parts clipping at the canvas boundary.
5. Asymmetry between left/right equivalent poses.
6. Abrupt or implausible poses in the GIF.

Automatic edge checks do not prove joint quality. Review all four JPG parts (all 48 poses) and the GIF before changing pivots or proceeding to production animation. The generator test verifies that all four parts exist, each contains 12 poses, and their file contents are distinct.
