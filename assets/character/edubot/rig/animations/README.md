# EduBot animation keyframes

The four approved starter loops remain unchanged:

- `idle.json`: relaxed standby motion.
- `wave.json`: friendly one-handed greeting.
- `talking.json`: alternating explanatory hand gestures.
- `walking.json`: gentle alternating leg and arm cycle.

Five additional standalone gesture loops are available:

| File | Gesture | Intended use |
|---|---|---|
| `explaining.json` | Two-handed explaining | Emphasizing an explanation |
| `thinking.json` | Thinking | Pauses, questions, or reflection |
| `surprised.json` | Surprised reaction | Unexpected facts or reveals |
| `celebrating.json` | Celebration | Success, milestones, or correct answers |
| `presenting.json` | Open-hand presentation | Introducing a topic or visual |

Pointing and thumbs-up gestures were removed from this set. These animations remain separate from the four approved loops. No rig centers, pivots, anchors, or source sprites were changed. The renderer interpolates key poses with smoothstep easing; `fps`, `transition_steps`, and optional `hold_steps` control timing.

## Render previews

Run from the repository root. Each command writes a GIF preview:

```bash
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/explaining.json --output assets/character/edubot/rig/explaining_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/thinking.json --output assets/character/edubot/rig/thinking_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/surprised.json --output assets/character/edubot/rig/surprised_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/celebrating.json --output assets/character/edubot/rig/celebrating_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/presenting.json --output assets/character/edubot/rig/presenting_preview.gif
```

## Facial expressions

The extracted asset set includes a blank face-screen alternative (`component_003.png`), two eye pairs, and six mouth pieces (`component_015.png`–`component_024.png`). `tools/edubot_face.py` composites these over a copy of the original head; the default face remains untouched when no expression is selected. The compositor does not modify layout centers, anchors, pivots, or body animation.

Generate a contact sheet before assigning semantic emotion names:

```bash
python tools/edubot_face.py
```

The output is `assets/character/edubot/rig/facial_expression_contact_sheet.jpg`. It shows the original face and all 12 eye/mouth combinations. Current catalog keys are deliberately component-based (for example `eyes_a_mouth_019`) until the visual combinations are reviewed.

Render any existing body animation with an optional face combination:

```bash
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/talking.json --expression eyes_a_mouth_019 --output output/edubot_talking_expression.gif
```

Omit `--expression` to retain the original happy face. Expression presets and adjustable normalized placement values are in `assets/character/edubot/rig/expressions.json`.

## Rig and renderer notes

The motion renderer supports hierarchical parent links in `rig/layout.json`:
- forearms inherit upper-arm rotation;
- hands inherit forearm and upper-arm rotation;
- lower legs/feet inherit upper-leg rotation.

Each layer's own rotation is applied around its configured pivot, followed by ancestor rotations. This is a 2D rigid-part hierarchy, not mesh deformation or inverse kinematics. Keep calibrated layer centers and joint anchors unchanged when tuning animation keyframes.

The talking loop uses body/hand gestures only; it does not animate the mouth or synchronize lip movement. Facial animation is a separate compositing layer.

## Regression tests

```bash
python -m unittest tests.test_edubot_motion -v
python -m unittest discover -s tests -v
```

Review all five new GIFs for joint gaps, overlaps, clipping, timing, and loop continuity before using them in published videos. The keyframes are initial motion studies and should be visually approved after local rendering.
