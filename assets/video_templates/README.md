# EduBot Shorts Video Renderer

The scene-based renderer composes existing EduBot animation GIFs into a vertical MP4. It does not modify the character rig, pivots, anchors, source sprites, or approved animation keyframes.

## Requirements

- Python 3.10+
- Dependencies from \`requirements.txt\` (Pillow is used by the renderer)
- FFmpeg installed and available as \`ffmpeg\` on PATH, with an H.264 encoder

## Render the example

From the repository root:

\`\`\`bash
python tools/edubot_video.py --config assets/video_templates/shorts_example.json
\`\`\`

Default output: \`output/edubot_short.mp4\`. Override it with \`--output path/to/video.mp4\`.

## Scene configuration

- \`video.width\`, \`video.height\`, \`video.fps\`: output format; example is 1080x1920 at 30 FPS.
- \`scenes\`: ordered list of scenes. Each scene needs \`duration\` in seconds.
- \`background\`: hex color or image path, relative to the JSON file.
- \`character.asset\`: path to one of the existing animation GIFs. \`x\` and \`y\` are normalized center coordinates (0–1); \`scale\` and \`opacity\` are optional.
- \`title\` and \`text\`: optional text overlays with \`font_size\`, \`color\`, \`y\` (pixel, \`top\`, \`center\`, or \`bottom\`), and \`align\`.
- \`transition\`: \`cut\` or \`fade\`; fade is applied at the beginning and end of that scene.
- \`subtitles\`: optional SRT path, synchronized against the complete video timeline.
- \`audio.narration\`, \`audio.music\`: optional audio paths. Volumes are independently configurable.

Paths in the JSON are resolved relative to the JSON file. The output directory is created automatically. No external media is downloaded.

## Regression tests

\`\`\`bash
python -m unittest tests.test_edubot_video -v
python -m unittest discover -s tests -v
\`\`\`

This milestone provides a deterministic scene compositor and local MP4 renderer. It does not yet provide automatic lip-sync, advanced transitions, word-level subtitle animation, or a graphical editor.

## Rig animation with timed facial expressions

A scene can render a rig animation directly instead of using a pre-rendered GIF:

```json
{
  "character": {
    "animation": "../character/edubot/rig/animations/talking.json",
    "layout": "../character/edubot/rig/layout.json",
    "expression_catalog": "../character/edubot/rig/expressions.json",
    "expression_events": [
      {"at": 0, "expression": "eyes_a_mouth_019"},
      {"at": 1.5, "expression": "eyes_b_mouth_022"}
    ]
  }
}
```

- `animation` points to an existing rig animation JSON; the body motion continues while the face changes.
- `layout` and `expression_catalog` are optional and default to the EduBot rig files.
- `expression` optionally sets the initial expression. Omit it to retain the original default face.
- `expression_events` is an ordered list of scene-local timestamps (seconds). Each event remains active until the next event. Use `null` as an expression value in the base `expression` field only to use the original face; timed events must reference a catalog key.
- Expression keys remain the neutral component IDs from the approved contact sheet. Emotion labels are intentionally not guessed; choose the desired visual combination by its contact-sheet entry.
- Existing `character.asset` GIF scenes remain fully supported.


### Smooth character movement

Add `position_keyframes` inside a scene's `character` object. Coordinates describe the character center as fractions of the video dimensions. Include a keyframe at `at: 0` for the starting position, then add later destinations. Movement is interpolated continuously at the video's FPS; `ease_in_out` is the default for natural starts/stops.

```json
"position_keyframes": [
  {"at": 0, "x": 0.5, "y": 0.68, "scale": 1.0},
  {"at": 1.2, "x": 0.18, "y": 0.8, "scale": 0.85},
  {"at": 2.6, "x": 0.82, "y": 0.8, "scale": 0.85},
  {"at": 4, "x": 0.5, "y": 0.68, "scale": 1.0}
]
```

Keyframe times must be strictly increasing and coordinates must stay within 0–1. Character animation and facial-expression timing continue independently while the character moves.
