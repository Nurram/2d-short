# 2d-short

EduBot 2D character assets, animation tooling, and vertical Shorts video production.

## Render an EduBot Short

Install Python dependencies and make sure FFmpeg is available on your system, then run from the repository root:

```bash
python -m pip install -r requirements.txt
python tools/edubot_video.py --config assets/video_templates/shorts_example.json
```

The example renders a 1080×1920, 30 FPS MP4 to `output/edubot_short.mp4`. Edit the scene JSON to choose existing EduBot animation GIFs, backgrounds, text, narration, music, and SRT subtitles.

See [the video renderer guide](assets/video_templates/README.md) for the scene format and options.

Run tests:

```bash
python -m unittest discover -s tests -v
```
