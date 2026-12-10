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
          <div className="kpi-kart pembe">
            <span className="kpi-etiket">Onay Bekleyen Taslak</span>
            <span className="kpi-deger">{o.bekleyen_taslak}</span>
            <span className="kpi-alt">
              Soru: {o.bekleyen_dagilim.soru} · Değerlendirme: {o.bekleyen_dagilim.degerlendirme} · Rapor: {o.bekleyen_dagilim.rapor}
            </span>
          </div>
          <div className="kpi-kart bordo">
            <span className="kpi-etiket">Yayımlanmış Soru Havuzu</span>
            <span className="kpi-deger">{o.aktif_soru_sayisi}</span>
            <span className="kpi-alt">{o.ders_sayisi} ders · {o.belge_sayisi} aktif ders belgesi</span>
          </div>
          <div className="kpi-kart yesil">
            <span className="kpi-etiket">Ödev &amp; Değerlendirme</span>
            <span className="kpi-deger">{o.teslim_sayisi} teslim</span>
            <span className="kpi-alt">{o.odev_sayisi} ödev · {o.kesin_not_sayisi} kesinleşen not</span>
          </div>
          <div className="kpi-kart koyu">
            <span className="kpi-etiket">Takip Edilen Öğrenci</span>
            <span className="kpi-deger">{o.ogrenci_sayisi}</span>
            <span className="kpi-alt">Takma kimlikli veri minimizasyonu</span>
          </div>
        </div>
      )}

      <Bolum
        baslik="Çalışma Alanları ve Ajan Akışları"
        sag={<button className="ikincil kucuk" onClick={yukle}>Yenile</button>}
      >
        <div className="ajan-izgara">
          <div className="ajan-kart bordo-vurgu">
            <div>
              <h3>Soru Oluşturma</h3>
              <p>
                Ders PDF&apos;lerindeki pasajlardan kazanıma uygun soru taslağı üretir; her soruyu belge, sürüm ve sayfa
                numarasına bağlar.
              </p>
            </div>
            <div className="satir">
              <button onClick={() => git("soru")}>Soru Üret →</button>
              <button className="ikincil" onClick={() => git("havuz")}>Soru Havuzu</button>
            </div>
          </div>

          <div className="ajan-kart yesil-vurgu">
            <div>
              <h3>Ödev Değerlendirme</h3>
              <p>
                Öğrenci yanıtını rubrik ölçütlerine göre kanıt, puan önerisi ve gerekçeyle analiz eder; nihai not ayrı
                öğretmen onayıyla kesinleşir.
              </p>
            </div>
            <div className="satir">
              <button className="yesil-buton" onClick={() => git("odevler")}>Ödevleri Aç →</button>
              <button className="ikincil" onClick={() => git("onay")}>Onay Kuyruğu</button>
            </div>
          </div>

          <div className="ajan-kart pembe-vurgu">
            <div>
              <h3>Öğrenci Takibi &amp; Veli Raporu</h3>
              <p>
                İzinli ders kayıtlarından deterministik gelişim özeti çıkarır ve kişisel verileri koruyarak veli
                bilgilendirme taslağı oluşturur.
              </p>
            </div>
            <div className="satir">
              <button onClick={() => git("ogrenciler")}>Öğrenciler →</button>
              <button className="ikincil" onClick={() => git("belgeler")}>Ders Belgeleri</button>
            </div>
          </div>
        </div>

        <div className="guvenlik-seridi">
          <span className="ilke-hap">✓ Kaynak yoksa uydurma yok</span>
          <span className="ilke-hap">✓ Son onay her zaman öğretmende</span>
          <span className="ilke-hap">✓ Çapraz ders ve öğrenci izolasyonu</span>
          <span className="ilke-hap">✓ Kişisel veri koruması</span>
          <span className="ilke-hap">✓ Tam denetim izi</span>
        </div>
      </Bolum>
    </>
  );
}
