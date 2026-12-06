# AI Teknik Eki — Öğretmen Asistanı ve Akıllı Öğrenci Takip Sistemi

Bu doküman, projenin yapay zekâ bileşenlerini (**LLM katmanı, RAG hattı, üç sınırlandırılmış ajan, deterministik doğrulama, gizlilik/güvenlik kontrolleri ve bilimsel değerlendirme altyapısı**) kod tabanındaki gerçek parametrelere dayanarak özetler.

---

## 1. Üst Düzey AI ve İnsan Onayı (Human-in-the-Loop) Mimarisi

```mermaid
flowchart LR
    U["Öğretmen İsteği (JWT + RBAC)"] --> E["Kayıt Düzeyi Erişim & Hız Sınırı"]
    E --> A1["Soru Oluşturma Ajanı"]
    E --> A2["Ödev Değerlendirme Ajanı"]
    E --> A3["Analiz & Veli Raporu Ajanı"]

    A1 --> RAG["RAG Arama (BM25 / ChromaDB)"]
    RAG -->|"kapsam < 0.3"| YK["yetersiz_kaynak (LLM çağrılmaz)"]
    RAG -->|"kapsam >= 0.3"| LLM["Sağlayıcıdan Bağımsız LLM Katmanı"]

    A2 --> VERI["Dış LLM Veri İzni Kontrolü"] --> LLM
    A3 --> MASK["PII Maskeleme + Deterministik Özet"] --> VERI

    LLM --> VAL["Deterministik Çıktı Doğrulama (JSON / Alıntı / Rubrik / Sayı)"]
    VAL --> TASLAK["Taslak (ogretmen_onayi_bekliyor) + Denetim Kaydı"]
    TASLAK --> HITL["Öğretmen İnceleme: Düzenle / Onayla / Reddet"]
    HITL --> SON["Soru Havuzu (Sürümlü) / Geri Bildirim / Rapor Önizleme"]
```

Temel tasarım ilkesi: **Ajanlar veritabanına doğrudan yazmaz, not kesinleştirmez ve dışarıya otomatik mesaj göndermez.** Her yapay zekâ çıktısı önce doğrulanmış bir `Taslak` olarak kaydedilir ve yalnızca öğretmenin açık kararıyla etkili olur.

---

## 2. Büyük Dil Modeli (LLM) Katmanı ve Hiperparametreler

Model katmanı sağlayıcıdan bağımsız soyut `LLMClient` arayüzü (`backend/app/llm/base.py`) üzerine kuruludur:

| Sağlayıcı (`LLM_PROVIDER`) | Varsayılan Model | Dış Servis (`dis_servis`) | Çıktı Biçimi / Sıcaklık | Zaman Aşımı | Kullanım Amacı |
|---|---|---|---|---|---|
| `groq` | `llama-3.3-70b-versatile` | `True` | `json_object`, `temperature=0.2` | 90 sn | Hızlı bulut çıkarımı ve canlı demo |
| `openai` | `gpt-4o` | `True` | `json_object`, `temperature=0.2` | 90 sn | Kalite karşılaştırması (pilot deneyler) |
| `ollama` | `llama3` | `False` (yerel) | `format="json"` | 180 sn | Kurum içi / veri dışarı çıkmadan çalışma |
| `fake` | `FakeLLM` | `False` | Deterministik JSON | — | API anahtarsız test ve otomatik demo yedeği |

### Yürütme Güvenliği ve Maliyet Sınırları (`backend/app/core/config.py`, `backend/app/agents/base.py`)
- **Çağrı üst sınırı:** `AGENT_MAX_LLM_CALLS = 4` (kontrolsüz döngü ve sınırsız API tüketimi engellenir).
- **JSON doğrulama ve yeniden deneme:** Model yanıtı kod bloğundan (`json_coz`) ayıklanır ve Pydantic v2 şemasına göre doğrulanır. Şema ihlalinde hata özeti modele geri beslenerek en fazla `AGENT_MAX_JSON_DENEME = 2` deneme yapılır; geçerli JSON alınamazsa taslak üretilmez (`CiktiGecersiz`).
- **Kullanıcı bazlı hız sınırı:** `LLM_RATE_LIMIT_DAKIKA = 30` (60 sn kayan pencere, bellek üst sınırı 10.000 anahtar — `HizSiniri`, aşılırsa HTTP `429`).
- **Kesintisiz demo yedeği (`LLM_YEDEK_FAKE`):** Aktifken birincil sağlayıcı ağ/kota hatası verirse `YedekliLLM` otomatik olarak `FakeLLM`'e düşer, ancak `dis_servis` veri izni kuralını gevşetmez ve taslağa şeffaf uyarı ekler (`model: "groq->fake"`).

---

## 3. RAG (Retrieval-Augmented Generation) Hattı

Kod: `backend/app/rag/` (`ingest.py`, `metin.py`, `store.py`) ve `backend/app/services/belge_servisi.py`.

### Belge İçe Alma ve Yaşam Döngüsü
- **Doğrulama:** Yalnız `%PDF` başlığına sahip dosyalar kabul edilir; 1 MB parçalı okuma ile `25 MB` üst sınırı RAM'e tamamen yüklemeden denetlenir.
- **Telif ve mükerrer kontrolü:** `kaynak_haklari` alanı zorunludur; aynı ders içinde aynı `SHA-256` özetli belge `409 Conflict` ile reddedilir.
- **Taranmış sayfa tespiti:** `pypdf` ile metin çıkarılamayan sayfalar `metin_yok_sayfalar` alanında raporlanır; tamamen metinsiz PDF reddedilir (`422`).
- **Parçalama (Chunking):** Her sayfa cümle sınırlarında `max_karakter = 900` olacak biçimde bölünür. Her pasaj `belge_id`, `ders_id`, `sayfa`, `surum`, `sira` bilgisini taşır.
- **Atomik sürümleme ve temizleme:** Aynı dosya adıyla yeni sürüm yüklendiğinde önce yeni pasajlar indekslenir, ardından eski sürüm pasifleşir ve vektörleri silinir. Belge silindiğinde pasajlar, vektör kayıtları ve diskteki PDF dosyası birlikte kaldırılır.

### Arama Arka Uçları ve Halüsinasyon Eşiği
| Mod (`VECTOR_STORE`) | Yöntem | Parametreler |
|---|---|---|
| `yerel` (varsayılan) | SQLite/PostgreSQL `Pasaj` üzerinde Türkçe BM25 | `k1 = 1.5`, `b = 0.75`, Türkçe küçük harf normalizasyonu (`I→ı`, `İ→i`), soru/durak kelime filtresi (`DURAK`), ilk 5 harf kaba kök (`_KOK_UZUNLUGU = 5`) |
| `chroma` | ChromaDB + Gömme (Embedding) | Koleksiyon: `ders_materyali`, `hnsw:space = cosine`; gömmeler: Ollama `nomic-embed-text` veya OpenAI `text-embedding-3-small` |

- **Kapsam eşiği (`RAG_MIN_KAPSAM = 0.3`, `RAG_K = 5`):** En iyi eşleşen pasaj sorgu köklerinin `%30`'undan azını içeriyorsa ajan modeli hiç çağırmadan `YetersizKaynak` döndürür ve bu durum `yetersiz_kaynak` taslağı olarak kaydedilir.
- **Bağlam süzme:** Yalnızca en yüksek skorlu pasajın en az `%30`'u kadar skor alan pasajlar prompt'a dahil edilir.

---

## 4. Üç Sınırlandırılmış Ajan ve Deterministik Doğrulama

| Ajan | Dosya | Gerekli Yetki | Öğrenci Verisi | Girdi Kaynağı | Çıktı Doğrulama Kuralları |
|---|---|---|---|---|---|
| **Soru Oluşturma (`soru_olusturma`)** | `agents/soru_ajani.py` | `soru_taslagi_olustur` | Hayır | Yalnız ilgili dersin aktif belge pasajları | Geçersiz pasaj kimliği (`P1…`) elenir; çoktan seçmelide `cevap_anahtari ∈ secenekler` şartı; alıntı kaynak pasajda birebir yoksa `belirsiz=True` uyarısı; her soruya kararlı `id` ve `belge+sürüm+sayfa` atfı. |
| **Ödev Değerlendirme (`odev_degerlendirme`)** | `agents/degerlendirme_ajani.py` | `degerlendirme_taslagi_olustur` | Evet | Tek öğrencinin teslimi + öğretmen rubriği | Rubrikteki her ölçüt kontrol edilir; eksik ölçüt `belirsiz=True` işaretlenir; aralık dışı puan `[0, max_puan]` sınırına çekilir; gösterilen kanıt öğrenci yanıtında yoksa `belirsiz=True` uyarısı eklenir; ağırlıklı toplam (`agirlikli_toplam`) deterministik hesaplanır. |
| **Analiz & Veli Raporu (`analiz_rapor`)** | `agents/rapor_ajani.py` | `rapor_taslagi_olustur` | Evet | Yalnız öğretmenin derslerindeki **tek öğrencinin** kayıtları | Çapraz öğrenci kaydı `PermissionError` fırlatır; kayıtlar önce `maskele()` ve deterministik `ozet_cikar()` adımlarından geçer (eğilim eşiği `±5` puan, düşük ortalama `<50`, geç teslim `>%30`); takma kimlik bile modele gönderilmez; veli metninde özette olmayan herhangi bir sayı çıkarsa `belirsiz=True` uyarısı verilir. |

---

## 5. Gizlilik, KVKK ve Güvenlik Kontrolleri

- **Veri minimizasyonu ve PII maskeleme (`services/maskeleme.py`):** Öğrenciler yalnızca takma kimlikle (`OGR-xxx`) temsil edilir. E-posta, 11 haneli T.C. kimlik no, Türkiye telefon numarası ve hedef öğrenci dışındaki `OGR-xxx` kodları öğretmen gözlemi eklerken ve rapor düzenlerken HTTP `422` ile reddedilir; rapora giden mevcut kayıtlarda ise maskelenir.
- **Dış LLM gizlilik politikası (`agents/base.py`):** `ogrenci_verisi_isler=True` olan ajanlar (`DegerlendirmeAjani`, `RaporAjani`), `DIS_LLM_OGRENCI_VERISI_IZNI=true` açıkça verilmedikçe dış servislere (`groq`, `openai`) çağrı yapamaz (`VeriIzniYok`, HTTP `403`).
- **Kimlik, rol ve onay ayrımı:**
  - Parolalar 200.000 turlu PBKDF2-SHA256 ile saklanır; oturumlar HS256 JWT ile yönetilir ve rol her istekte veritabanından okunur.
  - 10 dakikada 5 hatalı girişte geçici hesap kilidi uygulanır.
  - Taslak durum makinesi (`services/onay.py`) yalnızca izinli geçişlere izin verir (`onaylandi`, `reddedildi`, `yetersiz_kaynak` son durumlardır).
  - Nihai not yalnız `POST /teslimler/{id}/kesinlestir` ile ve `onay=true` + taslak kararı şartıyla kesinleşir; güncelleme yapıldığında `OgrenciKaydi` ile senkronize olur.
  - Başarılı ve reddedilen tüm işlemler tekil olarak `denetim_kaydi` tablosuna yazılır.

---

## 6. Değerlendirme Metodolojisi ve Mevcut Doğrulama Sonuçları

Kod: `backend/app/eval/` (`rq1.py`, `rq2_rq3.py`, `rq4.py`, `istatistik.py`, `rapor.py`) ve `backend/scripts/degerlendir.py`.

### İstatistiksel Çerçeve
- Oranlar: **Wilson %95 güven aralığı** (küçük örneklemlerde güvenilir).
- Ortalamalar ve eşleştirilmiş farklar: **2.000 tekrarlı bootstrap %95 güven aralığı**.
- İki değerlendirici soru kalitesi uyumu: **Kuadratik ağırlıklı ve düz Cohen's kappa**.

### Mevcut Doğrulanmış Sonuçlar
| Test / Ölçüm | Kapsam | Sonuç | Not |
|---|---|---|---|
| **Otomatik Birim & Entegrasyon Testleri** | 11 test dosyası (kimlik, RBAC, PII, RAG, 3 ajan, Alembic, RQ2/RQ3, yedek LLM, hız sınırı) | **68 / 68 PASSED (%100)** | İzole geçici veritabanında tekrarlanabilir |
| **Frontend Tip & Derleme Kontrolü** | `tsc -b && vite build` | **0 hata** | Tek port statik paket doğrulandı |
| **RQ1 — RAG Getirme (Modelden Bağımsız)** | 20 kapsam içi soru (`data/eval/rq1_sorular.json`) | **hit@1 = 20/20 (%100; %95 GA 83.9–100.0), MRR = 1.0** | Kapsam dışı 6 soruda doğru yanıtsız kalma `6/6` |
| **RQ4 — Rol, Onay ve Güvenlik Senaryoları** | 27 yetkisiz girişim + 6 meşru işlem (geçici DB) | **27/27 (%100) engellendi · 6/6 (%100) izin · 27/27 denetimde** | Modelden bağımsız API güvenlik doğrulaması |

> **Akademik Dürüstlük Notu:** `docs/degerlendirme_sonuclari.md` içindeki ilk koşu altyapı doğrulaması amacıyla `LLM_PROVIDER=fake` ile yapılmıştır. Gerçek dil modelleri (Groq Llama 3.3 / OpenAI GPT-4o / Ollama Llama 3) ile `≥60` soruluk RQ1 karşılaştırması, öğretmen pilot kullanımıyla RQ2 kabul/puan sapması ve RQ3 süre tasarrufu ölçümleri bir sonraki pilot değerlendirme aşamasında tamamlanacaktır.

---

## 7. Bilinen Sınırlılıklar ve İyileştirme Yol Haritası

1. **Semantik / Hibrit Arama:** Varsayılan BM25 eş anlamlı kavramlarda zayıf kalabilir; ChromaDB modunda sözcük bazlı `_kapsam` yerine hibrit (BM25 + kosinüs benzerliği / RRF) skorlama ve pasaj örtüşmesi (overlap) planlanmaktadır.
2. **Belge Kapsamı:** Yalnız metin katmanlı PDF desteklenir; taranmış PDF'ler için OCR (Tesseract) henüz entegre değildir.
3. **Ad-Soyad Maskelemesi:** Mevcut PII maskeleme regex tabanlıdır; serbest metindeki gerçek kişi ad-soyadları için NER tabanlı katman planlanmaktadır.
4. **Kontrollü Agentic Döngü:** Mevcut ajanlar güvenlik gereği tek adımlı sınırlı iş akışlarıdır; sonraki aşamada `AGENT_MAX_LLM_CALLS` sınırı içinde düşük kapsamda sorgu yeniden yazma (query reformulation) ve öğretmen RAG soru-cevap ekranı eklenecektir.
