# Canlı Demo Sunum Rehberi (5 Dakika)

## Başlatma (Tek Tık)
- Proje klasöründeki **`demo_baslat.bat`** dosyasına çift tıklayın.
- Tarayıcı otomatik olarak **`http://127.0.0.1:8000`** adresinde açılır (hem web arayüzü hem API tek porttan çalışır; Swagger: `http://127.0.0.1:8000/docs`).
- Sunum öncesi veritabanını temiz başlangıç haline döndürmek isterseniz **`demo_sifirla.bat`** dosyasını çalıştırın.
- **`demo_baslat.bat`** sunum sırasında `LLM_YEDEK_FAKE=true` korumasını otomatik etkinleştirir: internet varken `.env` içindeki gerçek **GPT-OSS 20B (Groq)** modeli çalışır; bağlantı veya kota sorunu yaşanırsa sunum kesilmeden şeffaf uyarıyla çevrimdışı güvenli yedeğe geçer.

## Demo Hesapları (Şifre: `demo1234` — giriş ekranında tek tık butonlar)
| Hesap | Rol | Sunumda Gösterilecekler |
|---|---|---|
| `ayse` | Öğretmen (Fen + Matematik) | Genel bakış, RAG arama, 3 ajan, onay kuyruğu, sürümlü soru havuzu, not kesinleştirme, veli raporu |
| `ogr002` | Öğrenci | Kesinleşmiş not (88) ve onaylı ölçüt bazlı öğretmen geri bildirimi |
| `ogr001` | Öğrenci | Canlı ödev teslimi (son teslim tarihi ve teslim kaydı senkronizasyonu) |
| `burak` | Öğretmen (Türkçe) | Çapraz ders veri izolasyonu (Fen kayıtlarını göremez) |
| `yonetici` | Okul Yöneticisi | Tüm başarılı ve engellenen işlemlerin denetim kaydı |

## Önerilen 5 Dakikalık Akış
1. **Genel Bakış (`ayse`):** Üst çubuktaki canlı model/RAG göstergesini, KPI kartlarını (bekleyen onaylar, yayımlı sorular, 30 takma kimlikli öğrenci) ve 3 ajan mimari özetini gösterin.
2. **RAG & Halüsinasyon Koruması (*Ders belgeleri* → *Soru üret*):**
   - `hucre_ders_notu.pdf` (Fen) ve `kesirler_ders_notu.pdf` (Matematik) belgelerini gösterin; `kloroplast bitki` aramasıyla sayfa atfını deneyin.
   - *Soru üret* ekranında `FEN-5-1` ile canlı soru taslağı üretin; ardından kaynakta olmayan `FEN-5-4` (Güneş sistemi) ile **uydurma yapmadan `Yetersiz kaynak`** döndüğünü gösterin.
3. **İnsan Onayı, Sürümlü Havuz & Sınav Kağıdı PDF (*Onay kuyruğu* → *Soru havuzu*):**
   - Bekleyen soru taslağını düzenleyip karar notuyla onaylayın; *Soru havuzu*'nda **v1 → v2 Sürümler** geçmişini gösterin.
   - **Sınav Kağıdı / PDF** butonuna tıklayarak tek tıkla üretilen **Öğrenci Sınav Kağıdı** ve **Cevap Anahtarı & Kaynaklar** yazdırma önizlemesini gösterin.
4. **Rubrikli Değerlendirme, Toplu Değerlendirme & Ayrı Not Kesinleştirme (*Ödevler*):**
   - Teslim listesinde tek tek uğraşmak yerine **Bekleyen Teslimleri Toplu Değerlendir** butonuyla sınıf teslimlerinin topluca taslağa dönüştürülebildiğini vurgulayın.
   - `OGR-003` için onay bekleyen değerlendirme taslağındaki kanıt alıntılarını ve **⚠ belirsiz** vurgusunu gösterin.
   - `OGR-002` için kesinleşmiş notu (88) ve modelin notu tek başına kesinleştirememesini vurgulayın.
5. **Öğrenci Takibi, PII Maskeleme & Güvenlik (*Öğrenciler* → `ogr002` → `yonetici`):**
   - *Öğrenciler*'de `OGR-001` gözlem kutusuna telefon numarası yazıp **422 kişisel veri reddini** canlı gösterin; onaylı veli raporunda **"Metni kopyala"** / **"Yazdır / PDF Kaydet"** akışını gösterin.
   - `ogr002` ile giriş yapıp öğrencinin yalnızca kendi onaylı geri bildirimini ve kesin notunu gördüğünü; `yonetici` ile giriş yapıp engellenen yetkisiz girişimlerin denetim kaydına yazıldığını gösterin.

## Sunum Öncesi Teknik Kontrol Listesi
- **Sentetik Veride Dış LLM İzni (`DIS_LLM_OGRENCI_VERISI_IZNI`):** Bulut model (`LLM_PROVIDER=groq` / `openai`) ile ödev değerlendirme ve veli raporu ajanlarını canlı çalıştırmak için `.env` içinde `DIS_LLM_OGRENCI_VERISI_IZNI=true` olmalıdır (yalnız sentetik veriyle). KVKK dış servis engelini (`403 VeriIzniYok`) canlı göstermek isterseniz `false` yapabilirsiniz; kurum içi yerel `ollama` modunda bu izne gerek yoktur.
- **Farklı Bilgisayarda Sunum:** `backend/.venv` klasörü kurulduğu bilgisayardaki Python yoluna bağlıdır. Sunum başka bir bilgisayarda yapılacaksa projeyi taşıdıktan sonra o bilgisayarda `python -m venv backend\.venv` ve `backend\.venv\Scripts\pip install -r backend\requirements.txt` adımlarını önceden bir kez çalıştırıp çevrimdışı prova yapın.
- **Canlı PDF Yükleme Sorusu İçin:** Jüri veya müşterinin yeni belge yükleme talebine karşı masaüstünde metin katmanlı (taranmış görsel olmayan) 3–5 sayfalık örnek bir MEB konu özeti PDF dosyası bulundurun.
