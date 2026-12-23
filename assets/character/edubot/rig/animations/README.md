# EduBot animation keyframes

Render the sample wave animation from the repository root:

```bash
python tools/edubot_motion.py
```

Output: `assets/character/edubot/rig/animation_preview.gif`.

The motion renderer now supports hierarchical parent links in `rig/layout.json`:
- forearms inherit upper-arm rotation;
- hands inherit forearm and upper-arm rotation;
- lower legs/feet inherit upper-leg rotation.

Each layer's own rotation is applied around its configured pivot, followed by its ancestor rotations. This is a 2D rigid-part hierarchy, not mesh deformation or inverse kinematics. Joint anchors and layer positions remain calibrated in `layout.json`.

Run regression tests:

```bash
python -m unittest tests.test_edubot_motion -v
python -m unittest discover -s tests -v
```

Review the GIF for joint gaps, overlaps, clipping, and unnatural rotation. Tune the animation keyframes only after confirming the neutral assembly and pivot positions.
