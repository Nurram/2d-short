# Timeline Produksi — Kenapa Bisa Ada Guntur?

Format: 1080 × 1920, 30 FPS. Durasi narasi: **55,818 detik**. Durasi video: **56,318 detik** (tambahan jeda 0,5 detik di akhir).
Seluruh batas scene mengikuti awal segmen WhisperX berikutnya; audio dan timing kata tidak digeser.

| Waktu | Durasi | Background | Isi narasi / visual |
|---|---:|---|---|
| 00:00.000–00:06.313 | 6,313 dtk | scene-01-storm-hook.png | Hook: suara menggelegar saat hujan, lalu dikenalkan sebagai guntur. |
| 00:06.313–00:10.054 | 3,741 dtk | scene-02-where-thunder-comes-from.png | Pertanyaan: dari mana suara guntur berasal? |
| 00:10.054–00:18.877 | 8,823 dtk | scene-03-lightning-electrical-charge.png | Penjelasan petir dan muatan listrik di awan atau antara awan dan bumi. |
| 00:18.877–00:24.819 | 5,942 dtk | scene-04-air-heats-up.png | Petir bersuhu sangat tinggi dan memanaskan udara di sekitarnya. |
| 00:24.819–00:30.328 | 5,509 dtk | scene-05-rapid-air-expansion.png | Udara panas mengembang cepat dan mulai menimbulkan gelombang suara. |
| 00:30.328–00:34.370 | 4,042 dtk | scene-06-sound-waves.png | Gelombang suara itulah yang terdengar sebagai guntur. |
| 00:34.370–00:44.073 | 9,703 dtk | scene-07-why-thunder-rumbles.png | Suara dari berbagai bagian jalur petir tiba pada waktu berbeda sehingga terdengar bergemuruh. |
| 00:44.073–00:50.476 | 6,403 dtk | scene-08-thunder-summary.png | Rangkuman hubungan petir, pemanasan udara, pemuaian, dan gelombang suara. |
| 00:50.476–00:55.818 | 5,342 dtk | scene-09-closing.png | Pertanyaan penutup dan salam TahuBot. |

Setelah narasi selesai pada 00:55.818, video menahan scene penutup selama **0,5 detik** tanpa audio agar kata terakhir tidak terpotong. Timing WhisperX tetap sama.

## Subtitle bubble
- Sumber teks dan waktu: `narration.json` (word-level WhisperX).
- Ukuran font: tetap 22 px pada kanvas 540 px (44 px pada output 1080 px).
- Lebar bubble: tetap 68% lebar kanvas.
- Tinggi bubble: tetap untuk dua baris; caption satu baris ditempatkan di tengah vertikal.
- Maksimal 2 baris; pengelompokan caption maksimal 6 token WhisperX dan 38 karakter, tanpa caption satu kata.
- Bubble tetap mengikuti posisi TahuBot dan tidak mengubah timing narasi.

## Transisi
Setiap scene memakai fade in dan fade out 0,30 detik. Pergantian scene ditempatkan pada batas narasi di atas, bukan di tengah penjelasan konsep.
