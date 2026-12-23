# Sunum ve Ürün Hazırlık Güncellemeleri (TODO)

Hoca (akademik jüri) ve müşteri (okul yönetimi / kurum) sunumları öncesinde projenin teknik derinliğini, saha kullanılabilirliğini ve sunum dayanıklılığını artırmak için yapılacak sıralı güncellemeler:

- [x] **1. RAG Parçalama ve Türkçe Kök Eşleştirme İyileştirmesi**
  - `backend/app/rag/ingest.py`: `pasajlara_bol()` fonksiyonuna sayfa numarasını bozmadan **cümle örtüşmesi (1 cümle overlap)** eklenmesi (blok sınırına denk gelen tanımların bağlam kaybetmesini önler).
  - `backend/app/rag/metin.py`: `tokenler()` fonksiyonuna 5 harf kaba kök kesimi öncesinde **Türkçe ünsüz yumuşaması normalizasyonu** (*kitabın → kitap*, *ağacın → ağaç*, *kağıdın → kağıt*, *rengin → renk* vb.) eklenmesi.

- [x] **2. Ödevler İçin Toplu Değerlendirme Taslağı Üretimi**
  - `backend/app/api/routes/odevler.py`: `POST /odevler/{odev_id}/toplu-degerlendirme-taslagi` uç noktasının eklenmesi (henüz taslağı olmayan teslimler için tek adımda rubrik değerlendirme taslağı üretimi, yetki/hız sınırı ve denetim kaydı ile).
  - `frontend/src/api/client.ts` & `frontend/src/pages/Odevler.tsx`: Öğretmenin 30 öğrenciye tek tek tıklaması yerine tek butonla bekleyen teslimler için toplu taslak üretebilmesi ve özet bildirim görmesi.

- [x] **3. Soru Havuzu "Yazdırılabilir Sınav Kağıdı & Cevap Anahtarı" ve URL Sekme Yönlendirmesi**
  - `frontend/src/pages/SoruHavuzu.tsx` & `frontend/src/styles.css`: Havuzdan soru seçme, sınav başlığı düzenleme, **"Öğrenci Sınav Kağıdı"** ile **"Cevap Anahtarı & Kaynak Atıfları"** önizlemesi ve tek tıkla **`Yazdır / PDF Kaydet`** özelliği.
  - `frontend/src/App.tsx`: Sekmelerin URL hash (`#ozet`, `#onay`, `#havuz` vb.) ile senkronize edilmesi (sayfa yenileme ve tarayıcı Geri/İleri tuşu desteği).

- [x] **4. Canlı Demo Dayanıklılığı ve Sunum Rehberi Güncellemesi**
  - `demo_baslat.bat`: Sunum modunda `LLM_YEDEK_FAKE=true` ortam değişkeninin otomatik etkinleştirilmesi (canlı sunumda ağ/kota kesintisinde şeffaf yedekle kesintisiz devam).
  - `docs/demo_sunum_rehberi.md`: Yeni eklenen *Sınav Kağıdı PDF*, *Toplu Ödev Değerlendirme*, *başka bilgisayara taşıma* ve *`DIS_LLM_OGRENCI_VERISI_IZNI`* kontrol notlarının eklenmesi.

- [x] **5. Otomatik Testler, Derleme ve Gerçek LLM (`groq`) Değerlendirme Koşusu**
  - `backend/tests/`: Cümle örtüşmesi, Türkçe yumuşama normalizasyonu ve toplu ödev değerlendirme uç noktası için yeni birim/entegrasyon testlerinin eklenmesi ve tüm `pytest` paketinin doğrulanması.
  - `frontend/`: `npm run build` (`tsc -b && vite build`) ile sıfır tip/derleme hatası kontrolü.
  - `docs/degerlendirme_sonuclari.md`: Gerçek dil modeliyle (`LLM_PROVIDER=groq`) `scripts/degerlendir.py` çalıştırılarak `fake` model raporunun gerçek bulgularla güncellenmesi (insan değerlendirici gerektiren CSV şablonlarının akademik dürüstlük ilkesine uygun korunması).
