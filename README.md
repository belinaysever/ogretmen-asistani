# Öğretmen Asistanı ve Akıllı Öğrenci Takip Sistemi

Trakya Üniversitesi — Bilişim Sistemleri ve Teknolojileri
Belinay Sever · Melek Buğutekin

Kaynak gösteren RAG ve görev sınırları belli üç ajanla öğretmene **taslak** üreten,
**son onayı her zaman öğretmene bırakan** karar destek sistemi.
Ayrıntılar: [`docs/proje_oneri_raporu.md`](docs/proje_oneri_raporu.md) · Mimari: [`docs/mimari.md`](docs/mimari.md) · AI Teknik Eki: [`docs/ai_teknik_eki.md`](docs/ai_teknik_eki.md)

## Hızlı başlangıç

### Seçenek 1 — Tek port sunum demosu (Windows, önerilen)

Bağımlılıklar bir kez kurulduktan sonra proje kökündeki **`demo_baslat.bat`** dosyasına çift tıklamanız yeterlidir:
- Zengin vitrin verisini hazırlar (`Fen Bilimleri` + `Matematik` ders notları, onaylı/bekleyen taslaklar, sürümlü soru havuzu ve denetim kayıtları),
- Web arayüzünü derleyip tek porttan (`http://127.0.0.1:8000`) sunar ve tarayıcıyı otomatik açar.
- Sunum öncesi verileri sıfırlamak için **`demo_sifirla.bat`** kullanılabilir; 5 dakikalık anlatım akışı için bkz. [`docs/demo_sunum_rehberi.md`](docs/demo_sunum_rehberi.md).

### Seçenek 2 — Geliştirme modu (Backend + Frontend ayrı)

Backend (Python 3.11+):

```bash
cd backend
# macOS / Linux:
python3 -m venv .venv && source .venv/bin/activate
# Windows (PowerShell):
# python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000/docs
```

İlk çalıştırmada `backend/dev.db` (SQLite) oluşur ve **sentetik** örnek veri yüklenir:
2 öğretmen, 1 yönetici, 30 öğrenci (OGR-001…; ilk üçünün hesabı var), Fen Bilimleri ders notu,
kazanımlar, rubrik ve ödev. Zengin sunum vitrinini eklemek için `python scripts/demo_hazirla.py --sifirla` çalıştırabilirsiniz.

Frontend (Node 18+), ayrı bir terminalde:

```bash
cd frontend
npm install
npm run dev                            # http://localhost:5173
# Tek port derleme (FastAPI üzerinden http://127.0.0.1:8000):
# npm run build
```

Portal giriş ekranıyla açılır. Geliştirme hesapları (şifre `demo1234`, yalnız örnek veri içindir):

| Kullanıcı adı | Rol |
|---|---|
| `ayse` | Öğretmen — Fen Bilimleri, Matematik |
| `burak` | Öğretmen — Türkçe |
| `yonetici` | Okul yöneticisi (yalnız denetim kaydı) |
| `ogr001` … `ogr003` | Öğrenci |

Veritabanı şeması Alembic ile yönetilir; sunucu açılışta şemayı kendisi günceller.
Model değiştirdiğinizde: `cd backend && alembic revision --autogenerate -m "açıklama"`.

Testler: `cd backend && pytest -q`

## Değerlendirme (rapor §8)

```bash
cd backend
python scripts/degerlendir.py            # sonuç: docs/degerlendirme_sonuclari.md
```

| RQ | Ne ölçülür | Veri kaynağı |
|---|---|---|
| RQ1 | RAG vs belgesiz: doğru sayfa atfı, sadakat, yanıtsız kalma; arama hit@k / MRR | `data/eval/rq1_sorular.json` (geçici veritabanında) |
| RQ2 | Kabul / düzenleyerek kabul / red oranı, çıkarılan soru, rubrik puan sapması | Portalda verilen gerçek öğretmen kararları (`dev.db`) |
| Soru kalitesi | 1–5 kazanım uyumu ve açıklık, doğru cevap, iki değerlendirici kappa | `data/eval/degerlendirici_puanlari.csv` |
| RQ3 | Aynı görevin manuel ve sistemle süresi, revizyon sayısı | `data/eval/is_yuku.csv` |
| RQ4 | Yetkisiz görüntüleme / not / rapor girişimlerinin engellenmesi, denetim kaydı | Otomatik senaryolar (geçici veritabanında) |

Her oran Wilson %95 güven aralığıyla, her ortalama bootstrap %95 güven aralığıyla raporlanır.
`LLM_PROVIDER=fake` ile üretilen model sonuçları raporda açıkça "gerçek bulgu değildir" olarak işaretlenir.

Varsayılan ayarlarla hiçbir API anahtarı veya Docker gerekmez (`LLM_PROVIDER=fake`, `VECTOR_STORE=yerel`).
Gerçek model için `.env.example` dosyasını `.env` olarak kopyalayıp `LLM_PROVIDER=groq`, `openai` veya `ollama` yapın.
Sunum/demo sırasında dış model bağlantısı kesilirse kesintisiz devam etmek için `LLM_YEDEK_FAKE=true` kullanılabilir (yedek devreye girdiğinde taslakta şeffaf uyarı gösterilir).

## Mimari (rapor §4)

| Katman | Kod |
|---|---|
| Kullanıcı kanalı | `frontend/` öğretmen portalı (+ geçici öğrenci ekranı), `mobile/` sonra |
| Ajan katmanı | `backend/app/agents/` — `soru_ajani`, `degerlendirme_ajani`, `rapor_ajani` |
| Workflow katmanı | `backend/app/services/` — onay durum makinesi, erişim, belge yönetimi, analiz, denetim |
| Model katmanı | `backend/app/llm/` — `fake` / `openai` (GPT-4o) / `ollama` (Llama 3) |
| Veri katmanı | `backend/app/models/` (SQLite/PostgreSQL), `backend/app/rag/` (BM25 veya ChromaDB) |

## Uygulama aşamaları (rapor §7)

- [x] 1. Analiz ve izinler — rol matrisi (`core/roles.py`), veri şeması, onay akışları
- [x] 2. Kaynak yönetimi + RAG — PDF içe alma, sürüm, mükerrer ayıklama, sayfa bağlı arama, silme
- [x] 3. Soru ajanı — kazanıma bağlı, kaynak doğrulamalı taslak → öğretmen onayı → soru havuzu
- [x] 4. Rubrik ajanı — ölçüt bazlı kanıt/puan/gerekçe; nihai not ayrı açık onayla
- [x] 5. Analiz/rapor ajanı — deterministik özet + veli dili; doğrulanamayan sayı uyarısı
- [x] 6. Test ve değerlendirme altyapısı — RQ1–RQ4 ölçümleri, güven aralıkları, değerlendirici uyumu (kappa)
- [ ] Pilot: gerçek modelle RQ1, öğretmen kullanımıyla RQ2/RQ3, iki değerlendiriciyle soru kalitesi

## Rapordaki kuralların koddaki karşılığı

| Kural | Nerede |
|---|---|
| Kaynak yoksa uydurma yok → "yetersiz kaynak" | `agents/soru_ajani.py`, `RAG_MIN_KAPSAM` |
| Her soru belge + sürüm + sayfaya bağlı; uydurma pasaj elenir | `agents/soru_ajani.py` |
| Model notu kesinleştiremez | `routes/odevler.py` `kesinlestir` (onay=true + taslak kararı şart) |
| Veliye otomatik gönderim yok | rapor yalnız onay + kopyala/dışa aktar |
| Çapraz öğrenci / ders erişimi yok | `services/erisim.py`, `agents/rapor_ajani.py` |
| Şifreli giriş, imzalı ve süreli oturum anahtarı, hatalı denemede kilit | `core/guvenlik.py`, `routes/kullanicilar.py` |
| Rol istemciden/anahtardan alınmaz, her istekte veritabanından okunur | `api/deps.py` |
| Yayımlanmış soru yerinde değişmez: sürüm + arşiv (§10 sürümlü soru havuzu) | `routes/sorular.py` |
| Kişisel veri (telefon, kimlik no, e-posta, başka öğrenci) gözlemde reddedilir, rapora giderken maskelenir | `services/maskeleme.py` |
| Dış LLM'e öğrenci verisi izinsiz gitmez | `agents/base.py` `VeriIzniYok` |
| Sınırlı LLM çağrısı / JSON denemesi ve hız sınırı | `agents/base.py`, `core/guvenlik.py` (`HizSiniri`) |
| Eski sürüm / silinen belge vektörleri temizlenir | `services/belge_servisi.py` |
| Her işlem (reddedilenler dahil) denetim kaydında | `services/denetim.py`, `GET /denetim` |
| Öğretmen düzenleme sayısı (RQ2 kabul/düzeltme oranı) | `Taslak.duzenleme_sayisi` |
