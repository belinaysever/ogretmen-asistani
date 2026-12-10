import { useEffect, useState } from "react";
import { api, OgrenciOdevi } from "../api/client";
import { Bolum, Hata, useIslem, useVeri } from "../components/ortak";

function OdevKarti({ o, yenile }: { o: OgrenciOdevi; yenile: () => void }) {
  const [yanit, setYanit] = useState(o.teslim?.yanit ?? "");
  const islem = useIslem();

  useEffect(() => {
    setYanit(o.teslim?.yanit ?? "");
  }, [o.teslim?.yanit, o.odev.id]);

  return (
    <article className="kart">
      <header className="kart-baslik">
        <span>
          <b>{o.odev.baslik}</b>
          {o.odev.ders_ad && <span className="rozet" style={{ marginLeft: 8 }}>{o.odev.ders_ad}</span>}
          {o.odev.son_teslim_tarihi && (
            <small style={{ marginLeft: 8 }}>
              Son teslim: {o.odev.son_teslim_tarihi.slice(0, 16).replace("T", " ")}
            </small>
          )}
        </span>
        {o.not !== null ? (
          <span className="rozet rozet-onaylandi">Kesinleşen Not: {o.not}</span>
        ) : o.teslim ? (
          <span className="rozet rozet-ogretmen_onayi_bekliyor">Değerlendirme Bekliyor</span>
        ) : (
          <span className="rozet">Teslim Edilmedi</span>
        )}
      </header>
      <p>{o.odev.aciklama}</p>
      <textarea
        rows={4}
        value={yanit}
        disabled={o.not !== null}
        placeholder="Ödev yanıtınızı buraya yazın…"
        onChange={(e) => setYanit(e.target.value)}
      />
      {o.not === null && (
        <div className="satir" style={{ marginTop: 8 }}>
          <button
            disabled={!yanit.trim() || islem.mesgul}
            onClick={() => islem.calistir(async () => { await api.teslimEt(o.odev.id, yanit); yenile(); })}
          >
            {o.teslim ? "Teslimi Güncelle" : "Ödevi Teslim Et"}
          </button>
        </div>
      )}
      {o.geri_bildirim && (
        <div className="geri-bildirim">
          <h4>Öğretmen Geri Bildirimi</h4>
          <p>{o.geri_bildirim.genel}</p>
          <ul>
            {o.geri_bildirim.olcutler.map((x) => (
              <li key={x.olcut}><b>{x.olcut}:</b> {x.gerekce}</li>
            ))}
          </ul>
        </div>
      )}
      <Hata mesaj={islem.hata} />
    </article>
  );
}

export default function OgrenciOdevleri() {
  const { veri, hata, yukle } = useVeri(() => api.benimOdevlerim(), []);
  const liste = veri ?? [];
  const teslimSayisi = liste.filter((x) => x.teslim !== null).length;
  const notSayisi = liste.filter((x) => x.not !== null).length;

  return (
    <>
      <div className="kpi-izgara" style={{ gridTemplateColumns: "repeat(3, minmax(0, 1fr))" }}>
        <div className="kpi-kart bordo">
          <span className="kpi-etiket">Atanan Ödev</span>
          <span className="kpi-deger">{liste.length}</span>
        </div>
        <div className="kpi-kart pembe">
          <span className="kpi-etiket">Teslim Edilen</span>
          <span className="kpi-deger">{teslimSayisi}</span>
        </div>
        <div className="kpi-kart yesil">
          <span className="kpi-etiket">Notlandırılan</span>
          <span className="kpi-deger">{notSayisi}</span>
        </div>
      </div>

      <Bolum baslik="Ödevlerim ve Geri Bildirimler" sag={<button className="ikincil kucuk" onClick={yukle}>Yenile</button>}>
        <Hata mesaj={hata} />
        {liste.map((o) => <OdevKarti key={o.odev.id} o={o} yenile={yukle} />)}
        {veri?.length === 0 && <p>Henüz tanımlanmış ödev bulunmuyor.</p>}
      </Bolum>
    </>
  );
}
