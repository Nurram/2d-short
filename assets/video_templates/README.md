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
