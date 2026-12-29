# Kenapa Bisa Ada Guntur? — TahuBot

## Aset dan konfigurasi

- `storyboard.json`: storyboard dengan timestamp berdasarkan transkrip WhisperX.
- `render.json`: konfigurasi video vertikal siap-render.
- `audio/narration.mp3`: audio narasi.
- `narration.json`, `narration.srt`, `narration.tsv`, `narration.vtt`, `narration.txt`: hasil transkripsi WhisperX yang sudah dikoreksi ejaan tanpa mengubah timing.
- `background/`: sembilan background yang akan dibuat terpisah dari karakter TahuBot.

## Render lokal

Jalankan dari root repository:

```bash
python tools/edubot_video.py \
  --config projects/kenapa-ada-guntur/render.json \
  --output output/kenapa-ada-guntur-preview.mp4
```

Pastikan Pillow, NumPy, SciPy, FFmpeg, dan FFprobe tersedia.

## Catatan produksi

Durasi timeline 55.818 detik. Seluruh durasi scene mengikuti rentang timestamp global storyboard. Audio dan timestamp WhisperX tidak boleh digeser. Musik latar dinonaktifkan.
