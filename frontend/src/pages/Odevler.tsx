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

function Teslimler({ odevId, onayaGit, kaliteYenile }: { odevId: number; onayaGit: () => void; kaliteYenile: () => void }) {
  const { veri, hata, yukle } = useVeri(() => api.teslimler(odevId), [odevId]);
  const yenileHepsi = () => { yukle(); kaliteYenile(); };
  const islem = useIslem();
  const topluIslem = useIslem();
  const [topluSonuc, setTopluSonuc] = useState<{ uretilen_sayisi: number; atlanan_sayisi: number } | null>(null);

  useEffect(() => {
    setTopluSonuc(null);
  }, [odevId]);

  const bekleyenTeslimler = (veri ?? []).filter((t) => !t.not && (!t.taslak || t.taslak.durum === "reddedildi"));

  return (
    <Bolum
      baslik={`Teslimler (${veri?.length ?? 0})`}
      sag={
        bekleyenTeslimler.length > 0 ? (
          <button
            className="yesil-buton kucuk"
            disabled={topluIslem.mesgul || islem.mesgul}
            onClick={() =>
              topluIslem.calistir(async () => {
                const res = await api.topluDegerlendir(odevId);
                setTopluSonuc(res);
                yenileHepsi();
              })
            }
          >
            {topluIslem.mesgul
              ? "Toplu değerlendiriliyor…"
              : `Bekleyen Teslimleri Toplu Değerlendir (${bekleyenTeslimler.length})`}
          </button>
        ) : undefined
      }
    >
      <Hata mesaj={hata ?? islem.hata ?? topluIslem.hata} />
      {topluSonuc && (
        <p className="basari" style={{ marginTop: 0, marginBottom: 10 }}>
          {topluSonuc.uretilen_sayisi} teslim için değerlendirme taslağı üretildi
          {topluSonuc.atlanan_sayisi > 0 ? ` (${topluSonuc.atlanan_sayisi} mevcut taslaklı/kesin notlu teslim atlandı)` : ""}.{" "}
          {topluSonuc.uretilen_sayisi > 0 && (
            <button className="ikincil kucuk" onClick={onayaGit}>Onay Kuyruğunda İncele →</button>
          )}
        </p>
      )}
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
                    onClick={() => islem.calistir(async () => { await api.degerlendir(t.id); yenileHepsi(); })}>
                    Yeniden değerlendir
                  </button>
                )}</>
            ) : (
              <button disabled={islem.mesgul} onClick={() => islem.calistir(async () => { await api.degerlendir(t.id); yenileHepsi(); })}>
                Rubrikle değerlendirme taslağı üret</button>
            )}
          </div>
          <KesinlestirFormu t={t} yenile={yenileHepsi} />
        </article>
      ))}
    </Bolum>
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
        {(() => {
          const toplamAgirlik = Math.round(rubrik.olcutler.reduce((acc, x) => acc + (Number(x.agirlik) || 0), 0) * 100) / 100;
          const standart = Math.abs(toplamAgirlik - 1) <= 0.02 || Math.abs(toplamAgirlik - 100) <= 0.5;
          return (
            <small className={standart ? "basari" : "uyari-metin"}>
              Ölçüt ağırlıkları toplamı: <b>{toplamAgirlik}</b> {standart ? "(standart 1.0 veya 100 ile uyumlu ✓)" : "(1.0 veya 100 olması önerilir)"}
            </small>
          );
        })()}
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
  const { veri: kalite, yukle: kaliteYukle } = useVeri(() => api.veriKalitesi(dersId), [dersId]);
  const [secili, setSecili] = useState<number | null>(null);
  const [yeni, setYeni] = useState(false);
  const [kaliteAcik, setKaliteAcik] = useState(false);
  const odevId = secili ?? odevler?.[0]?.id ?? null;
  return (
    <>
      <Bolum baslik="Ödevler ve Rubrik Yönetimi" sag={<button className="ikincil" onClick={() => setYeni(!yeni)}>{yeni ? "Kapat" : "+ Yeni ödev / rubrik"}</button>}>
        <Hata mesaj={hata} />
        {kalite && (
          <div className={`veri-kalite-cubugu ${kalite.toplam_uyari === 0 ? "temiz" : ""}`}>
            <div className="satir" style={{ justifyContent: "space-between" }}>
              <span>
                <b>Rubrik ve Not Veri Tutarlılığı:</b>{" "}
                {kalite.toplam_uyari === 0
                  ? "Eksik veya tutarsız rubrik/not kaydı bulunmuyor."
                  : `${kalite.rubrik_uyarilari.length} rubrik uyarısı · ${kalite.eksik_not_teslimler.length} kesinleşmemiş teslim · ${kalite.puan_sapmalari.length} yüksek puan farkı`}
              </span>
              {kalite.toplam_uyari > 0 && (
                <button className="ikincil kucuk" onClick={() => setKaliteAcik(!kaliteAcik)}>
                  {kaliteAcik ? "Gizle" : "Ayrıntıları Gör"}
                </button>
              )}
            </div>
            {kaliteAcik && kalite.toplam_uyari > 0 && (
              <ul style={{ margin: "8px 0 0", paddingLeft: 18 }}>
                {kalite.rubrik_uyarilari.map((u, i) => <li key={`r-${i}`}>{u.mesaj}</li>)}
                {kalite.odev_eksikleri.map((u, i) => <li key={`o-${i}`}>{u.mesaj}</li>)}
                {kalite.puan_sapmalari.map((u, i) => <li key={`s-${i}`}>{u.mesaj}</li>)}
                {kalite.eksik_not_teslimler.slice(0, 8).map((u) => <li key={`t-${u.teslim_id}`}>{u.mesaj}</li>)}
              </ul>
            )}
          </div>
        )}
        {yeni && <YeniOdev dersId={dersId} bitti={() => { setYeni(false); yukle(); kaliteYukle(); }} />}
        <div className="sekmeler">
          {odevler?.map((o) => (
            <button key={o.id} className={o.id === odevId ? "aktif" : ""} onClick={() => setSecili(o.id)}>{o.baslik}</button>
          ))}
        </div>
        {odevler?.length === 0 && <p>Bu derste ödev yok.</p>}
      </Bolum>
      {odevId && <Teslimler odevId={odevId} onayaGit={onayaGit} kaliteYenile={kaliteYukle} />}
    </>
  );
}
