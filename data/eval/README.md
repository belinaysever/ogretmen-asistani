# Değerlendirme verileri (rapor §8)

| Dosya | RQ | Kim doldurur | Açıklama |
|---|---|---|---|
| `rq1_sorular.json` | RQ1 | Proje ekibi / öğretmen | Doğru sayfası bilinen sorular. `kapsam_disi: true` sorularda sistemin yanıtsız kalması beklenir. En az 60 soruya genişletin. |
| `degerlendirici_puanlari.csv` | Soru üretimi | İki bağımsız değerlendirici | Onaylı/üretilmiş her soru için 1–5 puan. `soru_id` = soru havuzundaki id veya `taslakID-sıra`. `dogru_cevap`: 1 (doğru) / 0 (yanlış). |
| `is_yuku.csv` | RQ3 | Öğretmen (kronometre) | Aynı 15 görev hem `manuel` hem `sistem` koşulunda. `gorev_turu`: soru / degerlendirme / rapor. |

RQ2 (kabul/düzeltme) ve RQ3'teki karar süresi sistemin veritabanından otomatik okunur.
RQ4 güvenlik senaryoları her çalıştırmada geçici veritabanında yeniden üretilir.

Örnek satırlar:

```
soru_id,degerlendirici,kazanim_uyumu,aciklik,dogru_cevap
12,A,4,5,1
12,B,5,4,1
```

```
gorev_id,gorev_turu,kosul,dakika,revizyon_sayisi
G01,soru,manuel,18,0
G01,soru,sistem,7,1
```

Çalıştırma: `cd backend && python scripts/degerlendir.py` → `docs/degerlendirme_sonuclari.md`
