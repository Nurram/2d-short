# Timeline Produksi — Kenapa Bisa Ada Guntur?

Format: 1080 × 1920, 30 FPS. Voice-over: `audio/narration.wav`.
Durasi scene/narasi: **55,647 detik**. Durasi video: **56,147 detik** (tambahan jeda hening 0,5 detik di akhir).
Batas scene diperbarui mengikuti awal kalimat pada transkripsi WhisperX terbaru. Timing kata tidak digeser.

| Waktu | Durasi | Background | Isi narasi / visual |
|---|---:|---|---|
| 00:00.000–00:06.622 | 6,622 dtk | scene-01-storm-hook.png | Hook: suara menggelegar saat hujan dan diperkenalkan sebagai guntur. |
| 00:06.622–00:10.363 | 3,741 dtk | scene-02-where-thunder-comes-from.png | Pertanyaan: dari mana suara guntur berasal? |
| 00:10.363–00:19.551 | 9,188 dtk | scene-03-lightning-electrical-charge.png | Petir dan muatan listrik di awan atau antara awan dan bumi. |
| 00:19.551–00:25.596 | 6,045 dtk | scene-04-air-heats-up.png | Petir bersuhu sangat tinggi dan memanaskan udara di sekitarnya. |
| 00:25.596–00:30.561 | 4,965 dtk | scene-05-rapid-air-expansion.png | Udara panas mengembang cepat dan menimbulkan gelombang suara. |
| 00:30.561–00:34.444 | 3,883 dtk | scene-06-sound-waves.png | Gelombang suara itulah yang terdengar sebagai guntur. |
| 00:34.444–00:44.134 | 9,690 dtk | scene-07-why-thunder-rumbles.png | Mengapa guntur terdengar panjang: suara dari berbagai bagian jalur petir tiba pada waktu berbeda. |
| 00:44.134–00:51.202 | 7,068 dtk | scene-08-thunder-summary.png | Rangkuman hubungan petir, pemanasan udara, pemuaian, dan gelombang suara. |
| 00:51.202–00:55.647 | 4,445 dtk | scene-09-closing.png | Pertanyaan penutup dan salam TahuBot; lalu dilanjutkan jeda hening 0,5 detik. |

## Subtitle bubble
- Sumber teks dan waktu: `narration.json` (word-level WhisperX dari WAV terbaru).
- Font tetap 22 px pada kanvas 540 px; lebar bubble 68%; tinggi bubble tetap dua baris.
- Maksimal 2 baris, 6 token WhisperX, dan 38 karakter; tidak ada caption satu kata.
- Koreksi ejaan transkripsi: “panas”, “gelombang”, dan “pengetahuan”. Timestamp asli dipertahankan.

## Transisi
Semua scene tetap menggunakan fade 0,30 detik. Pergantian scene diselaraskan dengan awal bagian narasi yang baru; timing kata WhisperX tidak digeser. Renderer menambahkan jeda hening 0,5 detik setelah scene terakhir.
