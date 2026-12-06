# Değerlendirme sonuçları (rapor §8)

Oluşturulma: 2026-12-02 10:39 · Model: `fake` · Arama: `yerel`

> **Uyarı:** Bu çalıştırma sahte model (`LLM_PROVIDER=fake`) ile yapıldı. Model çıktısına dayanan
> ölçümler (yanıt atfı, sadakat, kabul oranları) **gerçek bulgu değildir**; yalnız ölçüm altyapısının
> çalıştığını gösterir. Getirme (RAG arama) ve RQ4 güvenlik sonuçları modelden bağımsızdır.

Örneklemler pilot tasarım içindir; sentetik veri sonuçları gerçek kullanıcı performansı olarak sunulmaz.

## RQ1 — Kaynaklı RAG vs belgesiz LLM

Soru seti: 20 kapsam içi, 6 kapsam dışı soru (`data/eval/rq1_sorular.json`; rapor hedefi ≥60).

**Getirme (modelden bağımsız)**

| Ölçüt | Sonuç |
|---|---|
| Doğru sayfa 1. sırada (hit@1) | 20/20 (%100.0; %95 GA 83.9–100.0) |
| Doğru sayfa ilk 3'te (hit@3) | 20/20 (%100.0; %95 GA 83.9–100.0) |
| MRR | ort 1.0, medyan 1.0 (n=20; %95 GA 1.0–1.0) |

**Yanıt koşulları**

| Ölçüt | RAG | Belgesiz |
|---|---|---|
| Doğru sayfa atfı (kapsam içi) | 20/20 (%100.0; %95 GA 83.9–100.0) | 0/20 (%0.0; %95 GA 0.0–16.1) |
| Sadakat göstergesi (yanıt kökleri kaynakta, 0–1) | ort 1.0, medyan 1.0 (n=20; %95 GA 1.0–1.0) | — (n=0) |
| Anahtar kavram doğruluğu (0–1) | ort 0.95, medyan 1.0 (n=20; %95 GA 0.85–1.0) | ort 0.05, medyan 0.0 (n=20; %95 GA 0.0–0.15) |
| Kapsam dışında doğru yanıtsız kalma | 6/6 (%100.0; %95 GA 61.0–100.0) | 6/6 (%100.0; %95 GA 61.0–100.0) |
| Kapsam içinde gereksiz yanıtsız kalma | 0/20 (%0.0; %95 GA 0.0–16.1) | 20/20 (%100.0; %95 GA 83.9–100.0) |

Doğru sayfa atfı farkı (RAG − belgesiz, eşleştirilmiş): **100.0 yp** (%95 GA 100.0 – 100.0).

Sadakat göstergesi otomatik ve kabadır (RAGAS benzeri); rapor §8a gereği manuel doğrulamayla birlikte raporlanmalıdır.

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
