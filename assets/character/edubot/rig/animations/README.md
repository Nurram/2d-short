# EduBot animation keyframes

The four approved starter loops remain unchanged:

- `idle.json`: relaxed standby motion.
- `wave.json`: friendly one-handed greeting.
- `talking.json`: alternating explanatory hand gestures.
- `walking.json`: gentle alternating leg and arm cycle.

Seven additional standalone gesture loops are available:

| File | Gesture | Intended use |
|---|---|---|
| `pointing.json` | Directional pointing | Indicating something on either side |
| `explaining.json` | Two-handed explaining | Emphasizing an explanation |
| `thinking.json` | Thinking | Pauses, questions, or reflection |
| `thumbs_up.json` | Approval pose | Positive feedback and encouragement |
| `surprised.json` | Surprised reaction | Unexpected facts or reveals |
| `celebrating.json` | Celebration | Success, milestones, or correct answers |
| `presenting.json` | Open-hand presentation | Introducing a topic or visual |

These are separate animation files. They do not replace or modify the four approved loops, and no rig centers, pivots, anchors, or source sprites were changed. The renderer interpolates key poses with smoothstep easing; `fps`, `transition_steps`, and optional `hold_steps` control timing.

## Render previews

Run from the repository root. Each command writes a GIF preview:

```bash
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/pointing.json --output assets/character/edubot/rig/pointing_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/explaining.json --output assets/character/edubot/rig/explaining_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/thinking.json --output assets/character/edubot/rig/thinking_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/thumbs_up.json --output assets/character/edubot/rig/thumbs_up_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/surprised.json --output assets/character/edubot/rig/surprised_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/celebrating.json --output assets/character/edubot/rig/celebrating_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/presenting.json --output assets/character/edubot/rig/presenting_preview.gif
```

**Visual limitation:** `thumbs_up.json` currently creates an approval arm pose using the existing hand sprite. It cannot form a distinct thumb silhouette until a dedicated hand graphic or hand-expression layer is created. Likewise, pointing is currently a directional arm/hand indication, not a separately articulated index finger.

## Rig and renderer notes

The motion renderer supports hierarchical parent links in `rig/layout.json`:
- forearms inherit upper-arm rotation;
- hands inherit forearm and upper-arm rotation;
- lower legs/feet inherit upper-leg rotation.

Each layer's own rotation is applied around its configured pivot, followed by ancestor rotations. This is a 2D rigid-part hierarchy, not mesh deformation or inverse kinematics. Keep calibrated layer centers and joint anchors unchanged when tuning animation keyframes.

The talking loop uses body/hand gestures only; it does not animate the mouth or synchronize lip movement. Facial animation requires a separate expression compositor.

## Regression tests

```bash
python -m unittest tests.test_edubot_motion -v
python -m unittest discover -s tests -v
```

Review all seven new GIFs for joint gaps, overlaps, clipping, timing, and loop continuity before using them in published videos. The keyframes are initial motion studies and should be visually approved after local rendering.
