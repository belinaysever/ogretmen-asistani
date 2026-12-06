TRAKYA ÜNİVERSİTESİ

BİLİŞİM SİSTEMLERİ VE TEKNOLOJİLERİ

**ÖĞRETMEN ASİSTANI VE**\
**AKILLI ÖĞRENCİ TAKİP SİSTEMİ**

**PROJE ÖNERİ RAPORU**

Belinay Sever

Melek Buğutekin

# **1. Proje özeti ve problem tanımı**

Öğretmenler ders materyali hazırlama, kazanımla uyumlu soru üretme,
ödevleri rubrikle değerlendirme, öğrenci ilerlemesini takip etme ve
velileri bilgilendirme gibi tekrarlanan görevler üstlenir. Büyük dil
modelleri bu işlerde taslak oluşturmayı kolaylaştırabilse de dayanağı
olmayan ifadeler, tutarsız puanlama, veri gizliliği ve öğretmen
denetiminin kaybı önemli risklerdir. Önerilen sistem, bu iş akışlarını
RAG ve sınırlandırılmış ajanlarla destekleyen; son onayı öğretmene
bırakan bir karar destek uygulamasıdır.

# **2. Amaç, hedefler ve kapsam**

**Genel amaç:** Öğretmenin yüklediği müfredat materyallerinden kaynak
göstererek soru üretmek, öğretmen rubriğine göre açıklanabilir geri
bildirim taslağı hazırlamak ve izinli öğrenci kayıtlarından veli
bilgilendirme özeti oluşturmak.

• Kazanım, sınıf düzeyi, zorluk, soru türü ve sayfa kaynağı
etiketlenebilen bir soru taslağı iş akışı oluşturmak.

• Rubriğin her ölçütü için gerekçe ve düzenlenebilir puan önerisi
üreten; notu otomatik kesinleştirmeyen değerlendirme iş akışı kurmak.

• Not/teslim/gözlem verileri üzerinden doğrulanabilir gelişim özeti ve
veliye uygun dilde rapor taslağı üretmek.

• Kaynak kullanımı, öğretmen onayı, veri erişim yetkileri, işlem geçmişi
ve ürün kalitesini ölçülebilir biçimde test etmek.

**Kapsam dışı:** Öğretmen onayı olmadan karne/not kesinleştirme, veliye
otomatik mesaj gönderme, öğrenci hakkında disiplin kararı verme ve
gerçek veri olmadan öğrenme başarısı tahmini bu aşamada kapsam dışında
tutulacaktır.

# **3. İlgili literatürden çıkarılan tasarım kararları**

Bu bölüm, ayrı literatür özeti belgesindeki 15 makaleyi yeniden anlatmak
yerine her çalışmanın proje tasarımında hangi kararı desteklediğini
gösterir. Her kaynağın ayrıntılı yöntem, bulgu ve sınırlılığı "Literatür
Özeti" belgesindedir.

  -----------------------------------------------------------------------
  **Kaynak**              **Mimari / ürün         **Dayandığı kanıt**
                          kararı**                
  ----------------------- ----------------------- -----------------------
  Wang ve diğerleri       Kapsam / etik           LLM eğitim kullanım
  (2024) · 2403.18105                             alanları ve
                                                  güvenilirlik riskleri;
                                                  tekil deney yok.

  Xu ve diğerleri (2024)  Model katmanı           Akıllı eğitimde LLM
  · 2405.13001                                    fırsatları ve
                                                  sınırlılıkları; nicel
                                                  etki yok.

  Chu ve diğerleri (2025) Üç ajan yapısı          İki eğitim ajanı grubu
  · 2503.11733                                    ve görev-planlama
                                                  riskleri.

  Matelsky ve diğerleri   Rubrik değerlendirme    FreeText ile ölçüte
  (2023) · 2308.02439                             bağlı açık uçlu yanıt
                                                  geri bildirimi.

  Wang ve diğerleri       Öğretmen denetimi       700+ öğretici, 1.000
  (2024) · 2410.03017                             öğrenci; konu
                                                  hâkimiyeti +4 yp, alt
                                                  grupta +9 yp.

  Molina ve diğerleri     Soru üretimi            46 öğrenci, 246 soru;
  (2024) · 2407.20578                             modeller 5 ölçüte göre
                                                  değerlendirildi.

  Zhang ve diğerleri      Raporlama               75 ders ve 742 yanıtla
  (2024) · 2407.01274                             öğretim elemanı
                                                  raporları.

  Piech ve diğerleri      Öğrenci takip çerçevesi Bilgi izleme
  (2015) · 1506.05908                             benchmark'ında AUC'de
                                                  %25 göreli kazanım.

  Ghosh ve diğerleri      İzleme /                Bazı bilgi izleme veri
  (2020) · 2007.12324     açıklanabilirlik        kümelerinde AUC'de
                                                  %6'ya kadar artış.

  Lewis ve diğerleri      RAG kaynak getirme      Üç açık uçlu soru-cevap
  (2020) · 2005.11401                             görevinde güçlü RAG
                                                  sonuçları.

  Gao ve diğerleri (2023) Belge indeksleme        Naive, Advanced ve
  · 2312.10997                                    Modular RAG
                                                  mimarilerini sentezler.

  Asai ve diğerleri       Kaynak doğrulama        7B ve 13B ölçeklerinde
  (2023) · 2310.11511                             kaynak alma/öz denetim
                                                  sonuçları.

  Es ve diğerleri (2023)  RAG metrikleri          RAG kalitesini üç ölçüm
  · 2309.15217                                    boyutuna ayırır.

  Wu ve diğerleri (2023)  Ajan orkestrasyonu      Araç kullanabilen çoklu
  · 2308.08155                                    ajan uygulama
                                                  örnekleri; eğitim
                                                  yüzdesi yok.

  Yao ve diğerleri (2022) Araçlı iş akışı         ALFWorld +34 yp,
  · 2210.03629                                    WebShop +10 yp; eğitim
                                                  verisi değil.
  -----------------------------------------------------------------------

## **a. Araştırma boşluğu ve özgün değer**

Çalışmaların bir bölümü soru üretimini (Molina ve diğerleri, 2024), bir
bölümü rubrikle geri bildirim vermeyi (Matelsky ve diğerleri, 2023),
bazıları da öğretici destek/öğrenci takibini (Wang ve diğerleri, 2024;
Piech ve diğerleri, 2015) ele alır. RAG ve çoklu ajan kaynakları ise
genel yöntem altyapısını sağlar (Lewis ve diğerleri, 2020; Wu ve
diğerleri, 2023). Bu projenin önerilen özgünlüğü yeni bir temel model
icat etmek değil, öğretmenin kaynakları, rubriği, takip kayıtları ve
nihai onayını aynı izlenebilir görev akışında birleştirmek; bu
bütünleşmenin etkisini ayrı metriklerle sınamaktır.

# **4. Sistem mimarisi**

Tasarım kanal, ajan, operasyonel iş akışı, model ve veri katmanlarından
oluşur; öğretmen onayı bunların üzerinde kontrol sağlar.

*(Mimari akış şeması ve katman ayrıntıları için bkz. [docs/mimari.md](mimari.md).)*

**Kullanıcı kanalı:** Öğretmen web portalı ve öğrenci mobil uygulaması
farklı izinlerle işlem başlatır. Rapor onayı ve not kesinleştirme yalnız
yetkili öğretmendedir.

**Ajan katmanı:** Üç ayrı agent: Soru Oluşturma, Ödev Değerlendirme,
Analiz & Rapor. Bir ajan diğerinin yetkisini otomatik devralamaz.

**Workflow katmanı:** Ders materyali, soru havuzuna RAG destekli erişim,
rubrik kuralları ve rapor şablonları deterministik doğrulama adımlarıyla
yönetilir.

**Model katmanı:** Metin üretimi/sınıflandırma/özetleme için görselde
belirtilen GPT-4o veya Llama 3, olası model seçenekleridir; seçimin
maliyet ve kalite deneyleriyle yapılması planlanır.

**Veri katmanı:** ChromaDB ders materyali gömmeleri ve kaynak sayfa
anahtarlarını; PostgreSQL öğrenci, ders, rubrik, not, rapor taslağı ve
denetim kayıtlarını saklar.

**Öğretmen onayı:** İnsan müdahalesi, otomatik puanı değiştirme, soru
önerisini düzenleme ve veli raporunu gözden geçirip onaylama adımlarını
içerir.

# **5. Ajanların görev sınırları ve örnek yürütme**

## **a. Soru oluşturma ajanı**

Girdi: ders, kazanım, sınıf düzeyi, zorluk ve öğretmenin yüklediği
PDF'ler. Araç: ilgili sayfaları getiren RAG araması. Çıktı: soru, cevap
anahtarı, kazanım etiketi, kaynak kimliği/sayfa ve güven uyarısı.
Öğretmen onaylamadan soru havuzuna yayımlanmaz.

## **b. Ödev değerlendirme ajanı**

Girdi: öğrenci yanıtı, beklenen kazanım ve öğretmen tarafından
tanımlanan ağırlıklı rubrik. İşlem: her ölçüte yönelik kanıt, olası puan
önerisi ve geri bildirim taslağı. Çıktı: gerekçeli değerlendirme;
belirsizlik işareti. Final not değişikliği yalnız öğretmenin ayrı
onayıyla mümkündür.

## **c. Analiz ve rapor ajanı**

Girdi: sadece erişim izni verilmiş öğrencinin ders, not, teslim ve
öğretmen gözlem kayıtları. İşlem: dönemsel karşılaştırma, eksik veriyi
görünür kılma, olumlu gelişme ve destek gerektiren alanları
denetlenebilir biçimde özetleme. Çıktı: kişisel veriyi gereksiz
paylaşmayan düzenlenebilir veli raporu taslağı.

## **d. Görev yürütme güvenliği**

Ajanlar zinciri önceden tanımlı görev durumları üzerinden yürür. Kaynak
bulunamazsa "yetersiz kaynak" hatası üretir; kontrolsüz tekrar
döngüleri, sınırsız API çağrıları, çapraz öğrenci erişimi ve dışarıya
otomatik gönderim yasaktır.

# **6. Veri kaynakları, şema ve hazırlama planı**

Proje henüz gerçek okul verisi topladığını iddia etmemektedir. İlk
doğrulama aşamasında telif ve kullanım izni uygun ders belgeleri ile
sentetik/anonimleştirilmiş öğrenci kayıtları kullanılacaktır. Gerçek
öğrenci verisi ancak kurum izni, rol bazlı yetkilendirme ve uygun hukuki
dayanak sağlanırsa projeye alınacaktır.

  ------------------------------------------------------------------------
  **Veri varlığı**        **Örnek alanlar**        **Kaynak / güvenlik
                                                   işlevi**
  ----------------------- ------------------------ -----------------------
  DersBelgesi             id, ders_id, sürüm,      Öğretmen PDF'si;
                          sayfa, kaynak_hakları    indeksleme sırasında
                                                   belge-sayfa izi

  Kazanım                 id, ders_id, sınıf,      Öğretmen/yıllık plan;
                          kazanım_metni            soru doğrulama

  Rubrik                  id, ödev_id, ölçüt,      Öğretmen tarafından
                          ağırlık, açıklama        önceden belirlenen
                                                   ölçüt

  ÖğrenciKaydı            öğrenci_takma_kimliği,   PostgreSQL; rol
                          ders, tarih, not, teslim izinleri, veride
                                                   minimizasyon

  Taslak                  id, görev, taslak_metni, Üretilmiş içerik;
                          kaynaklar, durum         "öğretmen onayı
                                                   bekliyor"

  DenetimKaydı            işlem, rol, tarih,       Denetim ve geri alma
                          kaynak_sürümü, onay      için iz
  ------------------------------------------------------------------------

## **a. Veri toplama ve temizlik**

Planlanan veri hazırlama adımları: (i) dosya türü ve tarama metni
kontrolü; (ii) sayfa ve ders etiketlerinin korunması; (iii) aynı
belgenin mükerrer sürümlerinin ayıklanması; (iv) öğrenci kimliğinin
takma adla temsil edilmesi; (v) eksik ve tutarsız rubrik/not alanlarının
raporlanması; (vi) test ve geliştirme kayıtlarının üretimden ayrılması.
Gömmeler yalnız izinli kaynaktan oluşturulur; kaynak silinirse ona ait
vektör kayıtları da silinir.

# **7. Uygulama aşamaları**

  -----------------------------------------------------------------------
  **Aşama**               **Çıktı**               **Tamamlama ölçütü**
  ----------------------- ----------------------- -----------------------
  1\. Analiz ve izinler   Kullanıcı rol matrisi,  Kapsam ve veri işleme
                          örnek veri şeması, onay koşullarının
                          akışları                tanımlanması

  2\. Kaynak yönetimi +   PDF içe alma,           Kaynak sürümü ile
  RAG                     indeksleme, sayfa bağlı pasajın eşleştirilmesi
                          arama                   

  3\. Soru ajanı          Kazanıma bağlı          Kaynak gösterimi ve
                          soru/cevap taslakları   öğretmen düzenlemesi

  4\. Rubrik ajanı        Ölçüt bazlı             Nihai notu öğretmen
                          değerlendirme ve        onayından ayırma
                          açıklama                

  5\. Analiz/rapor ajanı  Sentetik öğrenci        Veri alanlarının rapora
                          özetleri ve veli        izlenebilir aktarımı
                          taslağı                 

  6\. Test ve             Karşılaştırmalı kalite, Hata türlerinin
  değerlendirme           hız ve güvenlik raporu  belgelenmesi; risklerin
                                                  iyileştirilmesi
  -----------------------------------------------------------------------

# **8. Araştırma soruları ve değerlendirme planı**

Aşağıdaki örneklem büyüklükleri mevcut deney sonuçları değil, proje için
önerilen asgari pilot test tasarımıdır. Öğretmen ve kurum erişimi
sağlanamazsa pedagojiye ilişkin sonuçlar gerçek kullanıcı performansı
olarak sunulmayacak, yalnız sentetik test bulguları raporlanacaktır.

• RQ1: Kaynaklı RAG, belgesiz LLM yanıtına kıyasla doğru sayfa atfını ve
kaynak sadakatini artırır mı?

• RQ2: Rubrik ve kazanım koşulları, öğretmenin soru ve geri bildirim
taslağını kabul oranını değiştirir mi?

• RQ3: Onaylı rapor taslağı iş akışı, manuel raporlamaya göre tamamlanma
süresini azaltır mı?

• RQ4: Rol ve onay kontrolleri yetkisiz görüntüleme, not değiştirme ve
rapor gönderme girişimlerini engeller mi?

  -----------------------------------------------------------------------
  **Test**                **Önerilen pilot        **Ölçüt /
                          materyali**             karşılaştırma**
  ----------------------- ----------------------- -----------------------
  Müfredat sorusu         En az 60 kaynak cevaplı RAG / RAG'siz; doğru
                          öğretmen sorusu; ders   kaynak sayfası %,
                          ve kazanım dağılımı     sadakat, yanıtsız kalma
                          belirtilerek            hatası

  Soru üretimi            En az 60 oluşturulmuş   1--5 kazanım uyumu ve
                          soru; uygunluk için iki açıklık; doğru cevap,
                          değerlendirici          insan değerlendiriciler
                                                  arası uyum

  Ödev değerlendirmesi    En az 45                Ölçüt puan sapması,
                          anonim/sentetik yanıt + gerekçe doğruluğu,
                          öğretmen rubriği        kabul/red ve düzeltme
                                                  oranı

  Veli raporu             En az 30 sentetik       Veri alanı doğruluğu,
                          gelişim kaydı           yanıltıcı ifade, eksik
                                                  veri uyarısı

  İş yükü                 Aynı 15 görev manuel ve Tamamlama dakikası,
                          sistem destekli         revizyon sayısı, görev
                                                  başına iş maliyeti

  Gizlilik/rol            Öğretmen, öğrenci ve    Yetkisiz
                          yetkisiz kullanıcı için erişimin/izinsiz not ve
                          test senaryoları        rapor işleminin
                                                  reddedilmesi
  -----------------------------------------------------------------------

## **a. Analiz ilkeleri**

Nicel raporda örneklem n, deney koşulu, ortalama/medyan, yüzde veya
yüzde puan farkı, istatistiksel belirsizlik ve hata türü birlikte
gösterilecektir. Önceden belirlenmiş bir geçme eşiği bile sonuç yerine
geçmez. İnsan puanlarının tutarlılığı için iki değerlendirici arasında
uygun bir uyum ölçüsü; kaynaklı yanıtlar için manuel doğrulama ve RAGAS
benzeri otomatik sadakat göstergeleri raporlanacaktır (Es ve diğerleri,
2023).

# **9. Etik, izinler ve risk yönetimi**

• Gerçek öğrenci verileri kişisel veri niteliğindedir. İzin/hukuki
dayanak sağlanmadan dış LLM servisine kişisel öğrenci kaydı gönderilmez.

• Model çıktısı otomatik resmî not, öğrenciyi etiketleyen risk kararı ya
da veliye gönderilecek kesin metin olarak kullanılmaz.

• Hatalı veya kapsam dışı kaynak için yanıtsız kalma, ek kaynak isteme
ve kullanıcı uyarısı kuralları tanımlanır.

• Veli raporlarında ihtiyaç dışı özel bilgi ve diğer öğrencilere ait
veriler maskeleme ve rol denetimiyle dışlanır.

• Değiştirilen veya silinen PDF'lerin vektör kayıtları ve eski atıf
sürümleri tutarlı biçimde güncellenir.

• Geri bildirimde önyargı, öğrenci düzeyine uymama ve rubrik sapması
örnek olaylarla test edilir.

# **10. Beklenen çıktılar ve başarı değerlendirmesi**

Çıktılar: (1) öğretmen kontrolünde soru üretim arayüzü ve sürümlü soru
havuzu, (2) rubrik destekli puan/gerekçe taslağı, (3) öğrenci gelişim
özeti ve veli raporu önizlemesi, (4) kaynaklı yanıt ve atıf mekanizması,
(5) rol/onay/denetim kayıtları, (6) pilot karşılaştırma raporu. Projenin
başarılı sayılması yalnız uygulamanın çalışmasına değil, kaynak ve ölçüt
doğruluğunun güvenilir biçimde gösterilmesine bağlıdır.

# **11. Sonuç**

Önerilen sistem, eğitimde LLM'yi öğretmenin yerine geçen bir karar
verici değil, kaynak temelli ve denetlenebilir bir yardımcı olarak
konumlandırır. Soru, geri bildirim ve rapor ajanları arasındaki görev
sınırları; RAG, rubrik ve PostgreSQL/ChromaDB katmanlarıyla
desteklenecek; elde edilecek sonuçlar planlanan pilot çalışma
tamamlanmadan kanıtlanmış başarı olarak sunulmayacaktır.

# **Kaynakça** 

Asai, A., Wu, Z., Wang, Y., Sil, A., & Hajishirzi, H. (2023). Self-RAG:
Learning to Retrieve, Generate, and Critique through Self-Reflection
\[Ön baskı, arXiv:2310.11511\]. arXiv.
<https://arxiv.org/abs/2310.11511>

Chu, Z., Wang, S., Xie, J., Zhu, T., Yan, Y., Ye, J., Zhong, A., Hu, X.,
Liang, J., Yu, P. S., & Wen, Q. (2025). LLM Agents for Education:
Advances and Applications \[Ön baskı, arXiv:2503.11733\]. arXiv.
<https://arxiv.org/abs/2503.11733>

Es, S., James, J., Espinosa-Anke, L., & Schockaert, S. (2023). RAGAS:
Automated Evaluation of Retrieval Augmented Generation \[Ön baskı,
arXiv:2309.15217\]. arXiv. <https://arxiv.org/abs/2309.15217>

Gao, Y., Xiong, Y., Gao, X., Jia, K., Pan, J., Bi, Y., Dai, Y., Sun, J.,
Wang, M., & Wang, H. (2023). Retrieval-Augmented Generation for Large
Language Models: A Survey \[Ön baskı, arXiv:2312.10997\]. arXiv.
<https://arxiv.org/abs/2312.10997>

Ghosh, A., Heffernan, N., & Lan, A. S. (2020). Context-Aware Attentive
Knowledge Tracing \[Ön baskı, arXiv:2007.12324\]. arXiv.
<https://arxiv.org/abs/2007.12324>

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N.,
Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela,
D. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP
Tasks \[Ön baskı, arXiv:2005.11401\]. arXiv.
<https://arxiv.org/abs/2005.11401>

Matelsky, J. K., Parodi, F., Liu, T., Lange, R. D., & Kording, K. P.
(2023). A large language model-assisted education tool to provide
feedback on open-ended responses \[Ön baskı, arXiv:2308.02439\]. arXiv.
<https://arxiv.org/abs/2308.02439>

Molina, I. L., Švábenský, V., Minematsu, T., Chen, L., Okubo, F., &
Shimada, A. (2024). Comparison of Large Language Models for Generating
Contextually Relevant Questions \[Ön baskı, arXiv:2407.20578\]. arXiv.
<https://arxiv.org/abs/2407.20578>

Piech, C., Spencer, J., Huang, J., Ganguli, S., Sahami, M., Guibas, L.,
& Sohl-Dickstein, J. (2015). Deep Knowledge Tracing \[Ön baskı,
arXiv:1506.05908\]. arXiv. <https://arxiv.org/abs/1506.05908>

Wang, S., Xu, T., Li, H., Zhang, C., Liang, J., Tang, J., Yu, P. S., &
Wen, Q. (2024). Large Language Models for Education: A Survey and
Outlook \[Ön baskı, arXiv:2403.18105\]. arXiv.
<https://arxiv.org/abs/2403.18105>

Wang, R. E., Ribeiro, A. T., Robinson, C. D., Loeb, S., & Demszky, D.
(2024). Tutor CoPilot: A Human-AI Approach for Scaling Real-Time
Expertise \[Ön baskı, arXiv:2410.03017\]. arXiv.
<https://arxiv.org/abs/2410.03017>

Wu, Q., Bansal, G., Zhang, J., Wu, Y., Li, B., Zhu, E., Jiang, L.,
Zhang, X., Zhang, S., Liu, J., Awadallah, A. H., White, R. W., Burger,
D., & Wang, C. (2023). AutoGen: Enabling Next-Gen LLM Applications via
Multi-Agent Conversation \[Ön baskı, arXiv:2308.08155\]. arXiv.
<https://arxiv.org/abs/2308.08155>

Xu, H., Gan, W., Qi, Z., Wu, J., & Yu, P. S. (2024). Large Language
Models for Education: A Survey \[Ön baskı, arXiv:2405.13001\]. arXiv.
<https://arxiv.org/abs/2405.13001>

Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao,
Y. (2022). ReAct: Synergizing Reasoning and Acting in Language Models
\[Ön baskı, arXiv:2210.03629\]. arXiv.
<https://arxiv.org/abs/2210.03629>

Zhang, M., Lindsay, E. D., Thorbensen, F. B., Poulsen, D. B., & Bjerva,
J. (2024). Leveraging Large Language Models for Actionable Course
Evaluation Student Feedback to Lecturers \[Ön baskı, arXiv:2407.01274\].
arXiv. <https://arxiv.org/abs/2407.01274>
