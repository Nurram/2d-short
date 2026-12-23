# Kenapa Bisa Ada Hujan? — Render

## Aset dan konfigurasi

- `storyboard.json`: storyboard dan arahan visual.
- `render.json`: konfigurasi siap-render untuk 9 scene.
- `audio/narration.mp3`: narasi final.
- `narration.srt`: subtitle dari WhisperX.
- `background/`: 9 background PNG.

## Render lokal

Jalankan dari root repository:

```bash
python tools/edubot_video.py \
  --config projects/Kenapa-ada-hujan/render.json \
  --output output/kenapa-ada-hujan.mp4
```

Pastikan Pillow, NumPy, SciPy, dan FFmpeg tersedia sesuai `requirements.txt` dan README renderer.

## Catatan sinkronisasi

Durasi scene disusun berurutan mengikuti timestamp global storyboard, termasuk jeda narasi di antara subtitle. Total timeline adalah 62.832 detik. Subtitle tetap menggunakan timestamp asli dari WhisperX; jangan mengubah durasi audio atau menggeser subtitle.

Render pertama adalah draft review. Periksa posisi EduBot, keterbacaan subtitle, sinkronisasi audio, dan transisi visual sebelum finalisasi.
