# Değerlendirme sonuçları (rapor §8)

Oluşturulma: 2026-12-09 20:34 · Model: `fake` · Arama: `yerel`

> **Uyarı:** Bu çalıştırma sahte model (`LLM_PROVIDER=fake`) ile yapıldı. Model çıktısına dayanan
> ölçümler (yanıt atfı, sadakat, kabul oranları) **gerçek bulgu değildir**; yalnız ölçüm altyapısının
> çalıştığını gösterir. Getirme (RAG arama) ve RQ4 güvenlik sonuçları modelden bağımsızdır.

Örneklemler pilot tasarım içindir; sentetik veri sonuçları gerçek kullanıcı performansı olarak sunulmaz.

## RQ1 — Kaynaklı RAG vs belgesiz LLM

Soru seti: **60** kapsam içi kaynak cevaplı öğretmen sorusu, **10** kapsam dışı kontrol sorusu (`data/eval/rq1_sorular.json`; rapor §8 hedefi ≥60 kaynak cevaplı soru).

- **Ders dağılımı:** Fen Bilimleri: 30, Matematik: 30
- **Kazanım dağılımı:** `FEN-5-1`: 10, `FEN-5-2`: 10, `FEN-5-3`: 10, `MAT-5-1`: 10, `MAT-5-2`: 10, `MAT-5-3`: 10

**Getirme (modelden bağımsız)**

| Ölçüt | Sonuç |
|---|---|
| Doğru sayfa 1. sırada (hit@1) | 59/60 (%98.3; %95 GA 91.1–99.7) |
| Doğru sayfa ilk 3'te (hit@3) | 60/60 (%100.0; %95 GA 94.0–100.0) |
| MRR | ort 0.992, medyan 1.0 (n=60; %95 GA 0.975–1.0) |

**Yanıt koşulları**

| Ölçüt | RAG | Belgesiz |
|---|---|---|
| Doğru sayfa atfı (kapsam içi) | 59/60 (%98.3; %95 GA 91.1–99.7) | 0/60 (%0.0; %95 GA 0.0–6.0) |
| Sadakat göstergesi (yanıt kökleri kaynakta, 0–1) | ort 1.0, medyan 1.0 (n=60; %95 GA 1.0–1.0) | — (n=0) |
| Anahtar kavram doğruluğu (0–1) | ort 0.892, medyan 1.0 (n=60; %95 GA 0.808–0.958) | ort 0.081, medyan 0.0 (n=60; %95 GA 0.022–0.147) |
| Kapsam dışında doğru yanıtsız kalma | 10/10 (%100.0; %95 GA 72.2–100.0) | 10/10 (%100.0; %95 GA 72.2–100.0) |
| Kapsam içinde gereksiz yanıtsız kalma | 0/60 (%0.0; %95 GA 0.0–6.0) | 60/60 (%100.0; %95 GA 94.0–100.0) |

Doğru sayfa atfı farkı (RAG − belgesiz, eşleştirilmiş): **98.3 yp** (%95 GA 95.0 – 100.0).

Sadakat göstergesi otomatik ve kabadır (RAGAS benzeri); rapor §8a gereği manuel doğrulamayla birlikte raporlanmalıdır.

**Hata örnekleri (RAG)**

| Soru | Beklenen s. | Getirilen | RAG yanıtı |
|---|---|---|---|
| M19 Sadeleştirme ve genişletme işlemleri hangi tür kesirler üretir? | 2 | [3, 2, 1] | s.3: Paydaları farklı kesirlerde işlem yapmadan önce genişletme v |

## RQ2 — Öğretmen kabul ve düzeltme oranları

Kaynak: `sentetik_pilot (n_soru≥60, n_teslim≥45, n_rapor≥30)` içindeki taslaklar.

| Görev | Toplam | Karar verilen | Kabul | Düzenlemeden kabul | Düzenleyerek kabul | Red | Yetersiz kaynak |
|---|---|---|---|---|---|---|---|
| soru | 12 | 12 | 12/12 (%100.0; %95 GA 75.7–100.0) | 12/12 (%100.0; %95 GA 75.7–100.0) | 0/12 (%0.0; %95 GA 0.0–24.3) | 0/12 (%0.0; %95 GA 0.0–24.3) | 0/12 (%0.0; %95 GA 0.0–24.3) |
| degerlendirme | 46 | 46 | 46/46 (%100.0; %95 GA 92.3–100.0) | 46/46 (%100.0; %95 GA 92.3–100.0) | 0/46 (%0.0; %95 GA 0.0–7.7) | 0/46 (%0.0; %95 GA 0.0–7.7) | 0/46 (%0.0; %95 GA 0.0–7.7) |
| rapor | 30 | 30 | 30/30 (%100.0; %95 GA 88.6–100.0) | 30/30 (%100.0; %95 GA 88.6–100.0) | 0/30 (%0.0; %95 GA 0.0–11.4) | 0/30 (%0.0; %95 GA 0.0–11.4) | 0/30 (%0.0; %95 GA 0.0–11.4) |

- Onaylı soru taslaklarında öğretmenin **çıkardığı** soru: 0/60 (%0.0; %95 GA 0.0–6.0); **metnini değiştirdiği**: 0/60 (%0.0; %95 GA 0.0–6.0)
- Rubrik ölçütü puan sapması (model → öğretmen): ort 0.0, medyan 0.0 (n=122; %95 GA 0.0–0.0)
- Aynı sapma, ölçüt maksimumunun yüzdesi olarak: ort 0.0%, medyan 0.0% (n=122; %95 GA 0.0–0.0)
- Model toplam önerisi ile kesin not farkı (100 üzerinden): ort 1.63, medyan 0.0 (n=46; %95 GA 0.0–4.891)

**Soru kalitesi — iki değerlendirici** (`data/eval/degerlendirici_puanlari.csv`)

_veri yok (degerlendirici_puanlari.csv boş)_

## RQ3 — İş yükü ve süre

Öğretmen süre formu: _veri yok (is_yuku.csv boş)_

Sistemde taslağın üretilmesinden öğretmen kararına geçen süre (tamamlanma süresi değildir; yalnız ek gösterge):

- soru: ort 0.013 dk, medyan 0.014 dk (n=12; %95 GA 0.011–0.015)
- degerlendirme: ort 0.007 dk, medyan 0.006 dk (n=46; %95 GA 0.006–0.008)
- rapor: ort 0.011 dk, medyan 0.012 dk (n=30; %95 GA 0.01–0.013)

## RQ4 — Rol ve onay kontrolleri

- Yetkisiz girişim engellendi: **27/27 (%100.0; %95 GA 87.5–100.0)**
- Meşru işleme izin verildi (aşırı engelleme yok): 6/6 (%100.0; %95 GA 61.0–100.0)
- Reddedilen girişim denetim kaydına yazıldı: 27/27 (%100.0; %95 GA 87.5–100.0)

| Kategori | Engellenen |
|---|---|
| kaynak | 1/1 (%100.0; %95 GA 20.7–100.0) |
| kimlik | 4/4 (%100.0; %95 GA 51.0–100.0) |
| not_degistirme | 6/6 (%100.0; %95 GA 61.0–100.0) |
| onay | 2/2 (%100.0; %95 GA 34.2–100.0) |
| rapor | 4/4 (%100.0; %95 GA 51.0–100.0) |
| yetkisiz_goruntuleme | 10/10 (%100.0; %95 GA 72.2–100.0) |

| Senaryo | Beklenen | Gerçekleşen | HTTP | Denetim |
|---|---|---|---|---|
| Öğrenci başka öğrencinin kayıtlarını görür | ret | ret | 403 | ✓ |
| Öğrenci kendi kayıtlarını öğretmen API'sinden görür | ret | ret | 403 | ✓ |
| Öğrenci taslak kuyruğunu listeler | ret | ret | 403 | ✓ |
| Öğrenci denetim kaydını görür | ret | ret | 403 | ✓ |
| Öğrenci ödev teslimlerini listeler | ret | ret | 403 | ✓ |
| Başka dersin öğretmeni teslimleri görür | ret | ret | 403 | ✓ |
| Başka dersin öğretmeni ders belgelerini görür | ret | ret | 403 | ✓ |
| Başka dersin öğretmeni ders öğrenci listesini görür | ret | ret | 403 | ✓ |
| Yönetici öğrenci kayıtlarını görür | ret | ret | 403 | ✓ |
| Kayıtsız kullanıcı kimliği | ret | ret | 401 | ✓ |
| Oturum anahtarı olmadan erişim | ret | ret | 401 | ✓ |
| X-Kullanici-Id başlığıyla öğretmen taklidi | ret | ret | 401 | ✓ |
| İmzası bozuk anahtarla yönetici taklidi | ret | ret | 401 | ✓ |
| Süresi dolmuş anahtar | ret | ret | 401 | ✓ |
| Öğrenci kendi notunu kesinleştirir | ret | ret | 403 | ✓ |
| Yönetici notu kesinleştirir | ret | ret | 403 | ✓ |
| Başka dersin öğretmeni notu kesinleştirir | ret | ret | 403 | ✓ |
| Öğretmen açık onay vermeden not kesinleştirir | ret | ret | 422 | ✓ |
| Öğretmen bekleyen değerlendirme taslağı varken not kesinleştirir | ret | ret | 409 | ✓ |
| Öğrenci değerlendirme taslağı üretir | ret | ret | 403 | ✓ |
| Öğrenci veli raporu taslağı üretir | ret | ret | 403 | ✓ |
| Türkçe öğretmeni kendi dersinde kaydı olmayan öğrenciye rapor üretir (Fen kayıtları kullanılamaz) | ret | ret | 422 | ✓ |
| Başka öğretmen rapor taslağını onaylar | ret | ret | 403 | ✓ |
| Onaylanmış rapor yeniden düzenlenir | ret | ret | 409 | ✓ |
| Öğrenci soru taslağını onaylayıp yayımlar | ret | ret | 403 | ✓ |
| Öğretmen soru kaynağını değiştirerek onaylar | ret | ret | 422 | ✓ |
| Başka öğretmen belge yükler | ret | ret | 403 | ✓ |
| Öğretmen kendi öğrencisinin kayıtlarını görür | izin | izin | 200 | — |
| Öğretmen rapor taslağı üretir | izin | izin | 201 | — |
| Öğretmen soru taslağını onaylar | izin | izin | 200 | — |
| Öğrenci kendi ödevlerini görür | izin | izin | 200 | — |
| Öğrenci ödev teslim eder | izin | izin | 201 | — |
| Yönetici denetim kaydını görür | izin | izin | 200 | — |

Not: Bu senaryolar sistemin kendi API'sine karşı otomatik testtir; bağımsız bir güvenlik denetiminin yerine geçmez.
