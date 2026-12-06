import { api } from "../api/client";
import { Bolum, Hata, useVeri } from "../components/ortak";

type SayfaHedef = "onay" | "soru" | "havuz" | "belgeler" | "odevler" | "ogrenciler" | "denetim";

export default function Ozet({ git }: { git: (s: SayfaHedef) => void }) {
  const { veri: o, hata, yukle } = useVeri(() => api.ozet(), []);

  return (
    <>
      <Hata mesaj={hata} />
      {o && (
        <div className="kpi-izgara">
          <div className="kpi-kart vurgu">
            <span className="kpi-etiket">Onay Bekleyen Taslak</span>
            <span className="kpi-deger">{o.bekleyen_taslak}</span>
            <span className="kpi-alt">
              Soru: {o.bekleyen_dagilim.soru} · Değerlendirme: {o.bekleyen_dagilim.degerlendirme} · Rapor: {o.bekleyen_dagilim.rapor}
            </span>
          </div>
          <div className="kpi-kart ana">
            <span className="kpi-etiket">Yayımlanmış Soru Havuzu</span>
            <span className="kpi-deger">{o.aktif_soru_sayisi}</span>
            <span className="kpi-alt">{o.ders_sayisi} ders · {o.belge_sayisi} aktif ders belgesi</span>
          </div>
          <div className="kpi-kart basari">
            <span className="kpi-etiket">Ödev & Değerlendirme</span>
            <span className="kpi-deger">{o.teslim_sayisi} teslim</span>
            <span className="kpi-alt">{o.odev_sayisi} ödev · {o.kesin_not_sayisi} kesinleşen not</span>
          </div>
          <div className="kpi-kart mor">
            <span className="kpi-etiket">Takip Edilen Öğrenci</span>
            <span className="kpi-deger">{o.ogrenci_sayisi}</span>
            <span className="kpi-alt">Takma kimlikli (OGR-xxx) veri minimizasyonu</span>
          </div>
        </div>
      )}

      <Bolum
        baslik="Üç Sınırlandırılmış Ajan & İnsan Onaylı İş Akışı"
        sag={<button className="ikincil kucuk" onClick={yukle}>Özeti yenile</button>}
      >
        <div className="ajan-izgara">
          <div className="ajan-kart">
            <div>
              <h3>1. Soru Oluşturma Ajanı (RAG)</h3>
              <p>
                Yalnızca yüklenen ders PDF&apos;lerindeki pasajlardan kazanıma uygun soru taslağı üretir; her soruyu
                belge, sürüm ve sayfa numarasına bağlar. Kaynak yoksa uydurmak yerine <b>yetersiz kaynak</b> döner.
              </p>
            </div>
            <div className="satir">
              <button onClick={() => git("soru")}>Soru üret →</button>
              <button className="ikincil" onClick={() => git("havuz")}>Soru havuzu</button>
            </div>
          </div>

          <div className="ajan-kart">
            <div>
              <h3>2. Ödev Değerlendirme Ajanı</h3>
              <p>
                Öğrenci yanıtını öğretmen rubriğindeki her ölçüt için ayrı ayrı inceler; öğrenci metninden kanıt, puan
                önerisi ve gerekçe sunar. Nihai not yalnızca öğretmenin ayrı açık onayıyla kesinleşir.
              </p>
            </div>
            <div className="satir">
              <button onClick={() => git("odevler")}>Ödevleri aç →</button>
              <button className="ikincil" onClick={() => git("onay")}>Onay kuyruğu</button>
            </div>
          </div>

          <div className="ajan-kart">
            <div>
              <h3>3. Analiz & Veli Raporu Ajanı</h3>
              <p>
                Tek öğrencinin izinli ders kayıtlarından deterministik gelişim özeti çıkarır ve kişisel verileri
                maskeleyerek veli dili taslağı hazırlar. Otomatik gönderim yapılmaz; onay sonrası kopyalanır veya indirilir.
              </p>
            </div>
            <div className="satir">
              <button onClick={() => git("ogrenciler")}>Öğrencileri gör →</button>
              <button className="ikincil" onClick={() => git("belgeler")}>Ders belgeleri</button>
            </div>
          </div>
        </div>

        <div className="guvenlik-seridi">
          <span className="ilke-hap">✓ Kaynak yoksa uydurma yok</span>
          <span className="ilke-hap">✓ Son onay her zaman öğretmende</span>
          <span className="ilke-hap">✓ Çapraz ders / öğrenci izolasyonu</span>
          <span className="ilke-hap">✓ Kişisel veri (PII) maskeleme</span>
          <span className="ilke-hap">✓ Tüm işlemler denetim kaydında</span>
        </div>
      </Bolum>
    </>
  );
}
