import { useEffect, useState } from "react";
import { api, TeslimSatiri } from "../api/client";
import { Bolum, DurumRozeti, Hata, useIslem, useVeri } from "../components/ortak";

function KesinlestirFormu({ t, yenile }: { t: TeslimSatiri; yenile: () => void }) {
  const onerilen = t.not?.puan ?? t.taslak?.toplam_oneri ?? 0;
  const [puan, setPuan] = useState<number>(onerilen);
  const [onay, setOnay] = useState(false);
  const islem = useIslem();

  useEffect(() => {
    setPuan(onerilen);
  }, [onerilen, t.id]);

  const taslakKarariVar = !t.taslak || ["onaylandi", "reddedildi"].includes(t.taslak.durum);
  if (!taslakKarariVar) return <small>Önce değerlendirme taslağını onay kuyruğunda onaylayın/reddedin.</small>;
  return (
    <div className="satir">
      <input type="number" min={0} max={100} value={puan} style={{ width: 70 }}
        onChange={(e) => setPuan(Number(e.target.value))} />
      <label className="satir"><input type="checkbox" checked={onay} onChange={(e) => setOnay(e.target.checked)} />
        Notu kontrol ettim, kesinleştir</label>
      <button disabled={!onay || islem.mesgul}
        onClick={() => islem.calistir(async () => {
          await api.kesinlestir(t.id, { puan, onay, olcut_puanlari: t.taslak?.olcut_puanlari ?? [] });
          setOnay(false);
          yenile();
        })}>
        {t.not ? "Notu güncelle" : "Kesinleştir"}</button>
      <Hata mesaj={islem.hata} />
    </div>
  );
}

function Teslimler({ odevId, onayaGit }: { odevId: number; onayaGit: () => void }) {
  const { veri, hata, yukle } = useVeri(() => api.teslimler(odevId), [odevId]);
  const islem = useIslem();
  return (
    <>
      <Hata mesaj={hata ?? islem.hata} />
      {veri?.length === 0 && <p>Bu ödeve teslim yok.</p>}
      {veri?.map((t) => (
        <article key={t.id} className="kart">
          <header className="kart-baslik">
            <b>{t.ogrenci}</b>
            {t.not ? <span className="rozet rozet-onaylandi">Kesin not: {t.not.puan}</span>
              : <span className="rozet">Not yok</span>}
          </header>
          <p className="yanit">{t.yanit}</p>
          <div className="satir">
            {t.taslak ? (
              <>Değerlendirme taslağı #{t.taslak.id} <DurumRozeti durum={t.taslak.durum} />
                <small>öneri: {t.taslak.toplam_oneri}</small>
                {["ogretmen_onayi_bekliyor", "duzenlendi"].includes(t.taslak.durum) &&
                  <button className="ikincil" onClick={onayaGit}>İncele →</button>}
                {!t.not && (t.taslak.durum === "reddedildi" || t.taslak.belirsiz) && (
                  <button className="ikincil" disabled={islem.mesgul}
                    onClick={() => islem.calistir(async () => { await api.degerlendir(t.id); yukle(); })}>
                    Yeniden değerlendir
                  </button>
                )}</>
            ) : (
              <button disabled={islem.mesgul} onClick={() => islem.calistir(async () => { await api.degerlendir(t.id); yukle(); })}>
                Rubrikle değerlendirme taslağı üret</button>
            )}
          </div>
          <KesinlestirFormu t={t} yenile={yukle} />
        </article>
      ))}
    </>
  );
}

function YeniOdev({ dersId, bitti }: { dersId: number; bitti: () => void }) {
  const { veri: rubrikler, yukle: rubrikYukle } = useVeri(() => api.rubrikler(dersId), [dersId]);
  const { veri: kazanimlar } = useVeri(() => api.kazanimlar(dersId), [dersId]);
  const [odev, setOdev] = useState({ baslik: "", aciklama: "", rubrik_id: 0, kazanim_id: 0, son_teslim_tarihi: "" });
  const [rubrik, setRubrik] = useState({ ad: "", olcutler: [{ olcut: "", agirlik: 1, max_puan: 10, aciklama: "" }] });
  const islem = useIslem();
  const rubrikId = odev.rubrik_id || rubrikler?.[0]?.id || 0;

  return (
    <div className="iki-sutun">
      <div className="form">
        <h3>Yeni ödev</h3>
        <input placeholder="Başlık" value={odev.baslik} onChange={(e) => setOdev({ ...odev, baslik: e.target.value })} />
        <textarea placeholder="Açıklama" value={odev.aciklama} onChange={(e) => setOdev({ ...odev, aciklama: e.target.value })} />
        <select value={rubrikId} onChange={(e) => setOdev({ ...odev, rubrik_id: Number(e.target.value) })}>
          {rubrikler?.map((r) => <option key={r.id} value={r.id}>{r.ad}</option>)}
        </select>
        <select value={odev.kazanim_id} onChange={(e) => setOdev({ ...odev, kazanim_id: Number(e.target.value) })}>
          <option value={0}>Kazanım seçilmedi</option>
          {kazanimlar?.map((k) => <option key={k.id} value={k.id}>{k.kod}</option>)}
        </select>
        <label>Son teslim tarihi <small>(isteğe bağlı)</small>
          <input type="datetime-local" value={odev.son_teslim_tarihi}
            onChange={(e) => setOdev({ ...odev, son_teslim_tarihi: e.target.value })} />
        </label>
        <button disabled={!odev.baslik || !rubrikId} onClick={() => islem.calistir(async () => {
          await api.odevOlustur(dersId, {
            ...odev,
            rubrik_id: rubrikId,
            kazanim_id: odev.kazanim_id || null,
            son_teslim_tarihi: odev.son_teslim_tarihi ? new Date(odev.son_teslim_tarihi).toISOString() : null,
          });
          bitti();
        })}>Ödevi oluştur</button>
      </div>
      <div className="form">
        <h3>Yeni rubrik</h3>
        <input placeholder="Rubrik adı" value={rubrik.ad} onChange={(e) => setRubrik({ ...rubrik, ad: e.target.value })} />
        {rubrik.olcutler.map((o, i) => (
          <div key={i} className="kart">
            <div className="satir">
              <input placeholder="Ölçüt adı" value={o.olcut} onChange={(e) => setRubrik({
                ...rubrik, olcutler: rubrik.olcutler.map((x, j) => j === i ? { ...x, olcut: e.target.value } : x) })} />
              <input type="number" step={0.1} min={0.1} title="ağırlık" style={{ width: 70 }} value={o.agirlik}
                onChange={(e) => setRubrik({ ...rubrik, olcutler: rubrik.olcutler.map((x, j) => j === i ? { ...x, agirlik: Number(e.target.value) } : x) })} />
              <input type="number" min={1} title="maks. puan" style={{ width: 70 }} value={o.max_puan}
                onChange={(e) => setRubrik({ ...rubrik, olcutler: rubrik.olcutler.map((x, j) => j === i ? { ...x, max_puan: Number(e.target.value) } : x) })} />
              {rubrik.olcutler.length > 1 && (
                <button type="button" className="tehlike" title="Ölçütü kaldır"
                  onClick={() => setRubrik({ ...rubrik, olcutler: rubrik.olcutler.filter((_, j) => j !== i) })}>×</button>
              )}
            </div>
            <input placeholder="Ölçüt açıklaması (ajan değerlendirmesi için önerilir)" style={{ width: "100%", marginTop: 6 }}
              value={o.aciklama} onChange={(e) => setRubrik({
                ...rubrik, olcutler: rubrik.olcutler.map((x, j) => j === i ? { ...x, aciklama: e.target.value } : x) })} />
          </div>
        ))}
        <button className="ikincil" onClick={() => setRubrik({ ...rubrik, olcutler: [...rubrik.olcutler, { olcut: "", agirlik: 1, max_puan: 10, aciklama: "" }] })}>
          + Ölçüt</button>
        <button disabled={!rubrik.ad || rubrik.olcutler.some((o) => !o.olcut)} onClick={() => islem.calistir(async () => {
          await api.rubrikOlustur(dersId, rubrik);
          setRubrik({ ad: "", olcutler: [{ olcut: "", agirlik: 1, max_puan: 10, aciklama: "" }] });
          rubrikYukle();
        })}>Rubriği kaydet</button>
      </div>
      <Hata mesaj={islem.hata} />
    </div>
  );
}

export default function Odevler({ dersId, onayaGit }: { dersId: number; onayaGit: () => void }) {
  const { veri: odevler, hata, yukle } = useVeri(() => api.odevler(dersId), [dersId]);
  const [secili, setSecili] = useState<number | null>(null);
  const [yeni, setYeni] = useState(false);
  const odevId = secili ?? odevler?.[0]?.id ?? null;
  return (
    <>
      <Bolum baslik="Ödevler" sag={<button className="ikincil" onClick={() => setYeni(!yeni)}>{yeni ? "Kapat" : "+ Yeni ödev / rubrik"}</button>}>
        <Hata mesaj={hata} />
        {yeni && <YeniOdev dersId={dersId} bitti={() => { setYeni(false); yukle(); }} />}
        <div className="sekmeler">
          {odevler?.map((o) => (
            <button key={o.id} className={o.id === odevId ? "aktif" : ""} onClick={() => setSecili(o.id)}>{o.baslik}</button>
          ))}
        </div>
        {odevler?.length === 0 && <p>Bu derste ödev yok.</p>}
      </Bolum>
      {odevId && <Bolum baslik="Teslimler"><Teslimler odevId={odevId} onayaGit={onayaGit} /></Bolum>}
    </>
  );
}
