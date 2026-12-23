# EduBot animation keyframes

Render the sample wave animation from the repository root:

```bash
python tools/edubot_motion.py
```

Output: `assets/character/edubot/rig/animation_preview.gif`.

The prototype rotates each component around a named canvas anchor. It is useful for testing pivots and motion timing, but is not yet a hierarchical skeleton: child anchors do not automatically follow parent rotations. Tune the pivots and angles after reviewing the GIF before using it in final videos.
