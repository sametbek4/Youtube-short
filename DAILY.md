# Günlük Shorts üretimi: çalışma talimatı

Bu dosya her gün otomatik açılan oturumun izlediği talimattır. Hedef: **her gün 10 Short**,
izlenme potansiyeli yüksek, telif riski olmayan.

## 1. Kurulum (oturum başında)
```
pip install -q --break-system-packages faster-whisper
export HF_HUB_DISABLE_XET=1
# CONTACT_URL varsayılanı: https://github.com/sametbek4/Youtube-short (fetch.py)
```

## 2. Günün karışımı (10 video)
Her kategoriden **2'şer** video (toplam 10). Aynı gün aynı kaynak videodan en fazla
2 Short çıkar. `history.json`'daki kaynak+zaman aralıklarını tekrar kullanma.

| Kategori | Örnek | Müzik |
|---|---|---|
| Motivasyon | Tarihi konuşmalar, astronot röportajları, "asla vazgeçme" anları | epic |
| Komik anlar | 1930 ve öncesi sessiz komediler (Chaplin, Keaton, Lloyd, Laurel & Hardy) | hype |
| Önemli anlar | Tarihi olaylar, ilkler, dönüm noktaları | epic / ambient |
| Uzay & bilim | NASA'nın güncel görüntüleri, roket, Dünya manzaraları | hype / ambient |
| "İnanılmaz" | Tehlikeli dublörler (sessiz film), doğa olayları, rekorlar | hype |

## 3. Kaynaklar (öncelik sırasıyla)
1. **NASA** (`fetch.py nasa-search/nasa-get`): binlerce kamu malı video. Fırlatmalar, ISS'te
   sıfır yerçekimi komik anları, astronot röportajları (motivasyon), Dünya manzaraları.
2. **Wikimedia Commons** (`fetch.py commons-*`): sessiz komediler, tarihi konuşmalar,
   haber filmleri. 429 dönerse o gün zorlamadan atla.
3. **Kongre Kütüphanesi** (www.loc.gov, `fo=json` API): bazı kayıtlarda video dosyası yok;
   varsa kullan.
4. Kullanıcının kendi verdiği izinli/CC BY videolar (varsa `inbox.md`'de listelenir).

**YouTube'daki başkalarına ait videolar izinsiz indirilmez/kesilmez.** YouTube trendleri
yalnızca **konu ve format fikri** için kullanılır (ör. "en çok izlenen motivasyon konuşması
formatı"), içerik yukarıdaki telifsiz kaynaklardan bulunur.

## 4. Telif kuralları (pazarlık yok)
Sadece şu kaynaklar kullanılır:
- **ABD hükümeti yapımı içerik** (NASA, Beyaz Saray, ABD ordusu, NOAA): kamu malı.
- **ABD'de 1930 ve öncesi yayımlanmış** filmler (2026 itibarıyla kamu malı). Sesli dönem
  filmleri (1931 sonrası) KULLANILMAZ.
- Wikimedia Commons'ta lisansı **Public Domain / CC0 / CC BY / CC BY-SA** olanlar
  (CC BY ise kaynak satırına yazar adı eklenir). **NC veya ND lisanslılar kullanılmaz.**
- Müzik her zaman `musicgen.py` ile üretilir; hazır müzik kullanılmaz.
- Telifli müzik içeren kaynak videoların sesi kullanılmaz (`orig_vol: 0`).
- Kimseyi yanıltan veya küçük düşüren başlık yazılmaz; alıntılar doğru kişiye atfedilir.
  Konuşanın kim olduğundan emin değilsen isim yazma.

## 5. Üretim adımları (her video için)
1. `python3 scripts/fetch.py nasa-search|commons-search "<konu>"` ile aday bul,
   lisansı Commons sayfasından kontrol et, indir (`src/`).
2. Konuşma varsa: `python3 scripts/transcribe.py src/X src/X.json`.
   Konuşma yoksa (sessiz film / görüntü) kare özeti çıkar ve sahneleri gözle seç.
3. **En vurucu 20–45 saniyeyi** seç. İlk 2 saniyede olay başlamalı.
4. `configs/<tarih>/<no>_<ad>.json` yaz (içine `"batch": "<tarih>"` ekle → çıktı `out/<tarih>/`) (bkz. örnekler `scripts/configs2/`):
   kanca başlık (2 satır, büyük harf, merak uyandıran), Türkçe çeviri/anlatım satırları,
   müzik stili + `drop_at` (en vurucu an), gerekiyorsa `cuts`, `layout: full`, `pre`.
5. `python3 scripts/make_short.py configs/<tarih>/*.json`
6. Her videodan 1 kare al ve kontrol et: yazılar üst üste binmiyor, taşmıyor.

## 6. Teslim
- 10 videoyu kullanıcıya `SendUserFile` ile gönder (status: proactive).
- Her video için hazır yükleme metni ver: **başlık** (≤ 70 karakter, Türkçe),
  **açıklama** (2–3 cümle + kaynak/lisans satırı), **5–8 hashtag** (#shorts dahil).
- `history.json`'a günün kayıtlarını ekle, depoya commit + push yap.
- Bir kaynak indirilemezse (429 vb.) zorlamadan başka bir kaynağa geç ve raporda belirt.
