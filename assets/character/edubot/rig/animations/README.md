# EduBot animation keyframes

The production rig now has four starter motion loops:

- `idle.json`: subtle arm settling for an idle/standby state.
- `wave.json`: friendly one-handed greeting.
- `talking.json`: alternating explanatory hand gestures.
- `walking.json`: conservative alternating leg and arm cycle.

Each file defines key poses. The renderer interpolates between them with smoothstep easing and blends the final pose back to the first for a seamless loop. `fps` controls playback speed and `transition_steps` controls the number of rendered in-between frames per keyframe segment.

Render each preview from the repository root:

```bash
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/idle.json --output assets/character/edubot/rig/idle_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/wave.json --output assets/character/edubot/rig/wave_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/talking.json --output assets/character/edubot/rig/talking_preview.gif
python tools/edubot_motion.py --animation assets/character/edubot/rig/animations/walking.json --output assets/character/edubot/rig/walking_preview.gif
```

The talking loop currently uses body/hand gestures only. It does not animate the mouth or synchronize lip movement; the default face is baked into the head sprite. Facial animation requires a separate expression compositor and should be developed without overlaying the extracted alternative blank face screen on the current head.

The motion renderer supports hierarchical parent links in `rig/layout.json`:
- forearms inherit upper-arm rotation;
- hands inherit forearm and upper-arm rotation;
- lower legs/feet inherit upper-leg rotation.

Each layer's own rotation is applied around its configured pivot, followed by its ancestor rotations. This is a 2D rigid-part hierarchy, not mesh deformation or inverse kinematics. Do not change calibrated layer centers or joint anchors as part of animation-keyframe tuning.

Run regression tests:

```bash
python -m unittest tests.test_edubot_motion -v
python -m unittest discover -s tests -v
```

Review all four GIFs for joint gaps, overlaps, foot crossing, clipping, timing and loop continuity. These are initial conservative motion studies, not final production-approved animation. Tune keyframes only after reviewing the generated previews.
