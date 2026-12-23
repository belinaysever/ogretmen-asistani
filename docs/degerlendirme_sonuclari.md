# Değerlendirme sonuçları (rapor §8)

Oluşturulma: 2026-12-23 19:03 · Model: `groq (openai/gpt-oss-20b)` · Arama: `yerel`

Örneklemler pilot tasarım içindir; sentetik veri sonuçları gerçek kullanıcı performansı olarak sunulmaz.

## RQ1 — Kaynaklı RAG vs belgesiz LLM

Soru seti: **12** kapsam içi kaynak cevaplı öğretmen sorusu, **3** kapsam dışı kontrol sorusu (`data/eval/rq1_sorular.json`; rapor §8 hedefi ≥60 kaynak cevaplı soru).

- **Ders dağılımı:** Fen Bilimleri: 6, Matematik: 6
- **Kazanım dağılımı:** `FEN-5-1`: 2, `FEN-5-2`: 2, `FEN-5-3`: 2, `MAT-5-1`: 2, `MAT-5-2`: 2, `MAT-5-3`: 2

**Getirme (modelden bağımsız)**

| Ölçüt | Sonuç |
|---|---|
| Doğru sayfa 1. sırada (hit@1) | 12/12 (%100.0; %95 GA 75.7–100.0) |
| Doğru sayfa ilk 3'te (hit@3) | 12/12 (%100.0; %95 GA 75.7–100.0) |
| MRR | ort 1.0, medyan 1.0 (n=12; %95 GA 1.0–1.0) |

**Yanıt koşulları**

| Ölçüt | RAG | Belgesiz |
|---|---|---|
| Doğru sayfa atfı (kapsam içi) | 12/12 (%100.0; %95 GA 75.7–100.0) | 0/12 (%0.0; %95 GA 0.0–24.3) |
| Sadakat göstergesi (yanıt kökleri kaynakta, 0–1) | ort 0.986, medyan 1.0 (n=12; %95 GA 0.958–1.0) | ort 0.0, medyan 0.0 (n=12; %95 GA 0.0–0.0) |
| Anahtar kavram doğruluğu (0–1) | ort 1.0, medyan 1.0 (n=12; %95 GA 1.0–1.0) | ort 0.514, medyan 0.583 (n=12; %95 GA 0.25–0.764) |
| Kapsam dışında doğru yanıtsız kalma | 3/3 (%100.0; %95 GA 43.8–100.0) | 0/3 (%0.0; %95 GA 0.0–56.2) |
| Kapsam içinde gereksiz yanıtsız kalma | 0/12 (%0.0; %95 GA 0.0–24.3) | 0/12 (%0.0; %95 GA 0.0–24.3) |

Doğru sayfa atfı farkı (RAG − belgesiz, eşleştirilmiş): **100.0 yp** (%95 GA 100.0 – 100.0).

Sadakat göstergesi otomatik ve kabadır (RAGAS benzeri); rapor §8a gereği manuel doğrulamayla birlikte raporlanmalıdır.

## RQ2 — Öğretmen kabul ve düzeltme oranları

Kaynak: `sqlite:///./dev.db` içindeki taslaklar.

| Görev | Toplam | Karar verilen | Kabul | Düzenlemeden kabul | Düzenleyerek kabul | Red | Yetersiz kaynak |
|---|---|---|---|---|---|---|---|
| soru | 3 | 1 | 1/1 (%100.0; %95 GA 20.7–100.0) | 0/1 (%0.0; %95 GA 0.0–79.3) | 1/1 (%100.0; %95 GA 20.7–100.0) | 0/1 (%0.0; %95 GA 0.0–79.3) | 1/3 (%33.3; %95 GA 6.1–79.2) |
| degerlendirme | 2 | 1 | 1/1 (%100.0; %95 GA 20.7–100.0) | 0/1 (%0.0; %95 GA 0.0–79.3) | 1/1 (%100.0; %95 GA 20.7–100.0) | 0/1 (%0.0; %95 GA 0.0–79.3) | 0/2 (%0.0; %95 GA 0.0–65.8) |
| rapor | 2 | 1 | 1/1 (%100.0; %95 GA 20.7–100.0) | 1/1 (%100.0; %95 GA 20.7–100.0) | 0/1 (%0.0; %95 GA 0.0–79.3) | 0/1 (%0.0; %95 GA 0.0–79.3) | 0/2 (%0.0; %95 GA 0.0–65.8) |

- Onaylı soru taslaklarında öğretmenin **çıkardığı** soru: 0/3 (%0.0; %95 GA 0.0–56.2); **metnini değiştirdiği**: 0/3 (%0.0; %95 GA 0.0–56.2)
- Rubrik ölçütü puan sapması (model → öğretmen): ort 0.0, medyan 0.0 (n=3; %95 GA 0.0–0.0)
- Aynı sapma, ölçüt maksimumunun yüzdesi olarak: ort 0.0%, medyan 0.0% (n=3; %95 GA 0.0–0.0)
- Model toplam önerisi ile kesin not farkı (100 üzerinden): ort 1.0, medyan 1.0 (n=1; %95 GA nan–nan)

**Soru kalitesi — iki değerlendirici** (`data/eval/degerlendirici_puanlari.csv`)

_veri yok (degerlendirici_puanlari.csv boş)_

## RQ3 — İş yükü ve süre

Öğretmen süre formu: _veri yok (is_yuku.csv boş)_

Sistemde taslağın üretilmesinden öğretmen kararına geçen süre (tamamlanma süresi değildir; yalnız ek gösterge):

- soru: ort 3.0 dk, medyan 3.0 dk (n=1; %95 GA nan–nan)
- degerlendirme: ort 3.0 dk, medyan 3.0 dk (n=1; %95 GA nan–nan)
- rapor: ort 2.0 dk, medyan 2.0 dk (n=1; %95 GA nan–nan)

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
