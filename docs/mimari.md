# Mimari notlar

## Görev akışı

```
Öğretmen isteği ─► yetki + kayıt düzeyi erişim kontrolü ─► Ajan
                                                           │  (RAG araması / deterministik özet)
                                                           │  LLM (sınırlı çağrı, JSON şema doğrulaması)
                                                           ▼
                                             çıktı doğrulama (kaynak, rubrik, sayı)
                                                           ▼
                                        Taslak (ogretmen_onayi_bekliyor) + denetim kaydı
                                                           ▼
                               Öğretmen: düzenle / onayla / reddet  ─► etkiler:
                                 soru → soru havuzu · değerlendirme → öğrenci geri bildirimi
                                 rapor → önizleme/kopyala (gönderim yok)
                               Not: ayrı "kesinleştir" adımı (onay=true)
```

## Taslak durum makinesi

```
olusturuldu ──► ogretmen_onayi_bekliyor ──► duzenlendi ──► onaylandi
     │                    │                     │
     └► yetersiz_kaynak   └──────► reddedildi ◄─┘
```

`onaylandi`, `reddedildi`, `yetersiz_kaynak` son durumlardır. Kod: `backend/app/services/onay.py`

## Ajan sınırları

| Ajan | Gerekli yetki | Okuyabildiği veri | Doğrulama |
|---|---|---|---|
| Soru Oluşturma | soru_taslagi_olustur | Dersin aktif belge pasajları | pasaj kimliği, alıntı, cevap ∈ seçenekler |
| Ödev Değerlendirme | degerlendirme_taslagi_olustur | Tek teslim + rubrik | tüm ölçütler, puan aralığı, kanıt yanıtta mı |
| Analiz & Rapor | rapor_taslagi_olustur | Öğretmenin derslerindeki tek öğrencinin kayıtları | metindeki sayılar özette var mı |

## RAG

- PDF sayfaları cümle sınırında ~900 karakterlik pasajlara bölünür; her pasaj `belge_id`, `surum`, `sayfa` taşır.
- `VECTOR_STORE=yerel`: Pasaj tablosu üzerinde BM25 (Türkçe için 5 harflik kaba kök). Ek servis yok.
- `VECTOR_STORE=chroma`: ChromaDB + Ollama/OpenAI gömmeleri.
- "Kapsam" = sorgu köklerinin en iyi pasajda geçme oranı; `RAG_MIN_KAPSAM` altında ajan çalışmaz.
- RQ1 deneyinde iki depo ve "RAG'siz" koşul aynı arayüzle karşılaştırılabilir.

## API özeti

Tam liste: `http://localhost:8000/docs`. Kimlik: `POST /oturum/giris` ile alınan anahtar,
`Authorization: Bearer <anahtar>` başlığında gönderilir. (`X-Kullanici-Id` başlığı yalnız testlerde,
`GELISTIRME_KIMLIK_BASLIGI=true` iken çalışır.)

| Uç nokta | Açıklama |
|---|---|
| `POST /oturum/giris`, `GET /ben` | Giriş, oturumdaki kullanıcı |
| `GET /dersler`, `GET/POST /dersler/{id}/kazanimlar` | Dersler ve kazanımlar |
| `GET/POST /dersler/{id}/belgeler`, `DELETE /belgeler/{id}` | Belge yükleme/silme |
| `GET /dersler/{id}/ara?q=` | RAG aramasını dene |
| `POST /dersler/{id}/soru-taslagi`, `GET /dersler/{id}/sorular[?arsiv=true]` | Soru ajanı, soru havuzu |
| `PUT /sorular/{id}`, `DELETE /sorular/{id}`, `GET /sorular/{id}/surumler` | Yeni sürüm, arşiv, sürüm geçmişi |
| `GET /taslaklar`, `PATCH /taslaklar/{id}` | Onay kuyruğu |
| `POST /dersler/{id}/rubrikler`, `POST /dersler/{id}/odevler` | Rubrik ve ödev |
| `POST /odevler/{id}/teslim`, `GET /ben/odevler` | Öğrenci tarafı |
| `POST /teslimler/{id}/degerlendirme-taslagi`, `POST /teslimler/{id}/kesinlestir` | Değerlendirme, not |
| `GET /ogrenciler/{id}/kayitlar`, `POST /ogrenciler/{id}/gozlem` | Takip kayıtları, öğretmen gözlemi |
| `POST /ogrenciler/{id}/rapor-taslagi` | Veli raporu taslağı |
| `GET /denetim` | Denetim kaydı |
