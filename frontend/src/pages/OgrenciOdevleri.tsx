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
          {o.odev.ders_ad && <small> · {o.odev.ders_ad}</small>}
          {o.odev.son_teslim_tarihi && (
            <small> · son teslim: {o.odev.son_teslim_tarihi.slice(0, 16).replace("T", " ")}</small>
          )}
        </span>
        {o.not !== null ? <span className="rozet rozet-onaylandi">Not: {o.not}</span> : <span className="rozet">Not verilmedi</span>}
      </header>
      <p>{o.odev.aciklama}</p>
      <textarea rows={4} value={yanit} disabled={o.not !== null} onChange={(e) => setYanit(e.target.value)} />
      {o.not === null && (
        <button disabled={!yanit.trim() || islem.mesgul}
          onClick={() => islem.calistir(async () => { await api.teslimEt(o.odev.id, yanit); yenile(); })}>
          {o.teslim ? "Teslimi güncelle" : "Teslim et"}</button>
      )}
      {o.geri_bildirim && (
        <div className="geri-bildirim">
          <h4>Öğretmen geri bildirimi</h4>
          <p>{o.geri_bildirim.genel}</p>
          <ul>{o.geri_bildirim.olcutler.map((x) => <li key={x.olcut}><b>{x.olcut}:</b> {x.gerekce}</li>)}</ul>
        </div>
      )}
      <Hata mesaj={islem.hata} />
    </article>
  );
}

export default function OgrenciOdevleri() {
  const { veri, hata, yukle } = useVeri(() => api.benimOdevlerim(), []);
  return (
    <Bolum baslik="Ödevlerim">
      <p className="ipucu">Öğrenci mobil uygulaması gelene kadar bu ekran kullanılır.</p>
      <Hata mesaj={hata} />
      {veri?.map((o) => <OdevKarti key={o.odev.id} o={o} yenile={yukle} />)}
      {veri?.length === 0 && <p>Ödev yok.</p>}
    </Bolum>
  );
}
