import { useState } from "react";
import { api, Soru } from "../api/client";
import { Bolum, Hata, KaynakEtiketi, SORU_TURU_ETIKETI, ZORLUK_ETIKETI, useIslem, useVeri } from "../components/ortak";

function SoruDuzenle({ s, bitti }: { s: Soru; bitti: () => void }) {
  const [metin, setMetin] = useState(s.metin);
  const [secenekler, setSecenekler] = useState(s.secenekler);
  const [cevap, setCevap] = useState(s.cevap);
  const [not, setNot] = useState("");
  const islem = useIslem();
  return (
    <div className="form">
      <textarea value={metin} onChange={(e) => setMetin(e.target.value)} />
      {secenekler.length > 0 ? secenekler.map((o, i) => (
        <label key={i} className="satir">
          <input type="radio" checked={o === cevap} onChange={() => setCevap(o)} />
          <input value={o} onChange={(e) => {
            const y = [...secenekler];
            y[i] = e.target.value;
            if (o === cevap) setCevap(e.target.value);
            setSecenekler(y);
          }} />
        </label>
      )) : (
        <label>Cevap<input value={cevap} onChange={(e) => setCevap(e.target.value)} /></label>
      )}
      <input placeholder="Değişiklik notu (ör. dil düzeltmesi)" value={not} onChange={(e) => setNot(e.target.value)} />
      <div className="satir">
        <button disabled={islem.mesgul} onClick={() => islem.calistir(async () => {
          await api.soruDuzenle(s.id, { metin, secenekler, cevap, degisiklik_notu: not });
          bitti();
        })}>Yeni sürüm olarak kaydet</button>
        <button className="ikincil" onClick={bitti}>Vazgeç</button>
      </div>
      <p className="ipucu">Yayımlanmış soru yerinde değişmez; v{s.surum + 1} açılır, v{s.surum} arşivde kalır. Kaynak atfı korunur.</p>
      <Hata mesaj={islem.hata} />
    </div>
  );
}

function Surumler({ id, yenile }: { id: number; yenile: () => void }) {
  const { veri, hata, yukle } = useVeri(() => api.soruSurumleri(id), [id]);
  const islem = useIslem();
  return (
    <div className="surumler">
      <Hata mesaj={hata ?? islem.hata} />
      {veri?.map((v) => (
        <div key={v.id} className={v.aktif ? "" : "soluk"}>
          <div className="satir" style={{ justifyContent: "space-between" }}>
            <span>
              <b>v{v.surum}</b>{" "}
              <small>{v.olusturma?.slice(0, 16).replace("T", " ")}{v.degisiklik_notu && ` · ${v.degisiklik_notu}`}</small>
            </span>
            {!v.aktif && (
              <button
                className="ikincil kucuk"
                disabled={islem.mesgul}
                onClick={() => islem.calistir(async () => {
                  await api.soruGeriAl(v.id);
                  yukle();
                  yenile();
                })}
              >
                Bu sürüme geri dön
              </button>
            )}
          </div>
          <div>{v.metin} <small>→ {v.cevap}</small></div>
        </div>
      ))}
    </div>
  );
}

function SoruKarti({ s, yenile }: { s: Soru; yenile: () => void }) {
  const [mod, setMod] = useState<"gor" | "duzenle" | "surum">("gor");
  const islem = useIslem();
  return (
    <li className={s.aktif ? "" : "soluk"}>
      {mod === "duzenle" ? <SoruDuzenle s={s} bitti={() => { setMod("gor"); yenile(); }} /> : (
        <>
          <p>
            <b>{s.metin}</b>{" "}
            <span className="rozet">{SORU_TURU_ETIKETI[s.soru_turu] ?? s.soru_turu}</span>{" "}
            <span className="rozet">{ZORLUK_ETIKETI[s.zorluk] ?? s.zorluk}</span>{" "}
            <small>· v{s.surum}{!s.aktif && " · arşiv"}</small>
          </p>
          {s.secenekler.length > 0 && <ul>{s.secenekler.map((o) =>
            <li key={o} className={o === s.cevap ? "dogru" : ""}>{o}</li>)}</ul>}
          {s.secenekler.length === 0 && <p>Cevap: {s.cevap}</p>}
          <div className="satir">
            <KaynakEtiketi k={s.kaynak} />
            {s.aktif && <button className="ikincil kucuk" onClick={() => setMod("duzenle")}>Düzenle</button>}
            {s.surum > 1 || !s.aktif ? (
              <button className="ikincil kucuk" onClick={() => setMod(mod === "surum" ? "gor" : "surum")}>Sürümler</button>
            ) : null}
            {s.aktif && <button className="tehlike kucuk" disabled={islem.mesgul} onClick={() => {
              if (confirm("Soru arşivlensin mi? (silinmez, geçmişte kalır)"))
                islem.calistir(async () => { await api.soruArsivle(s.id); yenile(); });
            }}>Arşivle</button>}
          </div>
          {mod === "surum" && <Surumler id={s.id} yenile={yenile} />}
          <Hata mesaj={islem.hata} />
        </>
      )}
    </li>
  );
}

export default function SoruHavuzu({ dersId }: { dersId: number }) {
  const [arsiv, setArsiv] = useState(false);
  const [aramaGirdi, setAramaGirdi] = useState("");
  const [ragSorgu, setRagSorgu] = useState("");
  const [zorluk, setZorluk] = useState("tumu");
  const { veri, hata, yukle } = useVeri(() => api.sorular(dersId, arsiv, ragSorgu), [dersId, arsiv, ragSorgu]);

  const liste = (veri ?? []).filter((s) => {
    const metinOk = ragSorgu
      ? true
      : (!aramaGirdi.trim() || s.metin.toLowerCase().includes(aramaGirdi.trim().toLowerCase()));
    const zorlukOk = zorluk === "tumu" || s.zorluk === zorluk;
    return metinOk && zorlukOk;
  });

  const disariAktar = () => {
    const satirlar = liste.map((s, i) => {
      const sec = s.secenekler.length
        ? s.secenekler.map((o, j) => `   ${String.fromCharCode(65 + j)}) ${o}`).join("\n") + "\n"
        : "";
      return `${i + 1}. ${s.metin} (${s.zorluk}, v${s.surum})\n${sec}   Cevap: ${s.cevap}\n   Kaynak: ${s.kaynak.dosya_adi} s.${s.kaynak.sayfa} v${s.kaynak.surum}\n`;
    });
    const blob = new Blob([satirlar.join("\n")], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `soru_havuzu_ders_${dersId}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <Bolum baslik="Soru Havuzu (RAG Destekli & Sürümlü)" sag={
      <div className="satir">
        <form className="satir" onSubmit={(e) => { e.preventDefault(); setRagSorgu(aramaGirdi.trim()); }}>
          <input
            placeholder="Kavramla RAG ara (ör. hücre zarı)…"
            value={aramaGirdi}
            onChange={(e) => {
              setAramaGirdi(e.target.value);
              if (!e.target.value.trim()) setRagSorgu("");
            }}
            style={{ minWidth: 200 }}
          />
          <button className="ikincil kucuk" type="submit">RAG Getir</button>
          {ragSorgu && (
            <button className="ikincil kucuk" type="button" onClick={() => { setAramaGirdi(""); setRagSorgu(""); }}>
              Sıfırla
            </button>
          )}
        </form>
        <select value={zorluk} onChange={(e) => setZorluk(e.target.value)}>
          <option value="tumu">Tüm zorluklar</option>
          <option value="kolay">Kolay</option>
          <option value="orta">Orta</option>
          <option value="zor">Zor</option>
        </select>
        <label className="satir"><input type="checkbox" checked={arsiv} onChange={(e) => setArsiv(e.target.checked)} />
          Arşivi göster</label>
        {liste.length > 0 && <button className="ikincil kucuk" onClick={disariAktar}>Dışa aktar (.txt)</button>}
      </div>}>
      <Hata mesaj={hata} />
      {liste.length === 0 && <p>Bu kritere uygun onaylanmış soru yok.</p>}
      <ol className="soru-listesi">
        {liste.map((s) => <SoruKarti key={s.id} s={s} yenile={yukle} />)}
      </ol>
    </Bolum>
  );
}
