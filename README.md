# Youtube-short

Telifsiz kaynaklardan (NASA, ABD hükümeti, kamu malı sessiz filmler) Türkçe altyazılı,
özgün müzikli YouTube Shorts üreten hat.

- `scripts/make_short.py`: 9:16 kurgu, kelime kelime altyazı, Türkçe çeviri, müzik karışımı
- `scripts/musicgen.py`: özgün, telifsiz müzik sentezi (epic / hype / ambient)
- `scripts/transcribe.py`: kelime zamanlamalı konuşma tanıma (faster-whisper)
- `scripts/fetch.py`: NASA ve Wikimedia Commons'tan arama/indirme
- `DAILY.md`: her gün 5 Short üretmek için çalışma talimatı
- `history.json`: kullanılmış kaynaklar (tekrarı önlemek için)

Kullanım: `python3 scripts/make_short.py configs2/05_liftoff_pov.json` → `out/`
