import { useEffect, useState } from "react";
import { api, OlcutDeg, Taslak, UretilenSoru } from "../api/client";
import {
  AJAN_ETIKETI, Bolum, DurumRozeti, GOREV_ETIKETI, Hata, KaynakEtiketi, Uyarilar, useIslem, useVeri,
} from "../components/ortak";

const BEKLEYEN = ["ogretmen_onayi_bekliyor", "duzenlendi"];

export function SoruTaslagiGorunumu({ metin }: { metin: { sorular: UretilenSoru[] } }) {
  return (
    <ol className="soru-listesi">
      {metin.sorular.map((s, i) => (
        <li key={i}>
          <p><b>{s.soru}</b></p>
          {s.secenekler.length > 0 && <ul>{s.secenekler.map((o) =>
            <li key={o} className={o === s.cevap_anahtari ? "dogru" : ""}>{o}</li>)}</ul>}
          {s.secenekler.length === 0 && <p>Cevap: {s.cevap_anahtari}</p>}
          <KaynakEtiketi k={s.kaynak} />
          {s.kaynak_alinti && <blockquote>{s.kaynak_alinti}</blockquote>}
          <Uyarilar liste={s.uyarilar} />
        </li>
      ))}
    </ol>
  );
}

function SoruDuzenleyici({ metin, degis }: { metin: any; degis: (m: any) => void }) {
  const sorular: UretilenSoru[] = metin.sorular;
  const guncelle = (i: number, alan: Partial<UretilenSoru>) =>
    degis({ ...metin, sorular: sorular.map((s, j) => (j === i ? { ...s, ...alan } : s)) });
  return (
    <ol className="soru-listesi">
      {sorular.map((s, i) => (
        <li key={i}>
          <textarea value={s.soru} onChange={(e) => guncelle(i, { soru: e.target.value })} />
          {s.secenekler.length > 0 && (
            <div className="secenekler">
              {s.secenekler.map((o, k) => (
                <label key={k} className="satir">
                  <input type="radio" checked={o === s.cevap_anahtari}
                    onChange={() => guncelle(i, { cevap_anahtari: o })} />
                  <input value={o} onChange={(e) => {
                    const yeni = [...s.secenekler];
                    yeni[k] = e.target.value;
                    guncelle(i, { secenekler: yeni, cevap_anahtari: o === s.cevap_anahtari ? e.target.value : s.cevap_anahtari });
                  }} />
                </label>
              ))}
            </div>
          )}
          {s.secenekler.length === 0 && (
            <label>Cevap anahtarı
              <input value={s.cevap_anahtari} onChange={(e) => guncelle(i, { cevap_anahtari: e.target.value })} />
            </label>
          )}
          <div className="satir">
            <KaynakEtiketi k={s.kaynak} />
            <button className="ikincil" onClick={() =>
              degis({ ...metin, sorular: sorular.filter((_, j) => j !== i) })}>Soruyu çıkar</button>
          </div>
          {s.kaynak_alinti && <blockquote>{s.kaynak_alinti}</blockquote>}
          <Uyarilar liste={s.uyarilar} />
        </li>
      ))}
    </ol>
  );
}

function DegerlendirmeDuzenleyici({ metin, degis, salt }: { metin: any; degis: (m: any) => void; salt: boolean }) {
  const olcutler: OlcutDeg[] = metin.olcutler;
  return (
    <>
      <table>
        <thead><tr><th>Ölçüt</th><th>Kanıt (öğrenci yanıtından)</th><th>Gerekçe</th><th>Puan</th></tr></thead>
        <tbody>
          {olcutler.map((o, i) => (
            <tr key={o.id} className={o.belirsiz ? "belirsiz" : ""}>
              <td><b>{o.olcut}</b><br /><small>ağırlık {o.agirlik} · {o.aciklama}</small></td>
              <td>{o.kanit ? <q>{o.kanit}</q> : <i>kanıt yok</i>}</td>
              <td>{o.gerekce}{o.belirsiz && <div className="uyari-metin">⚠ belirsiz</div>}</td>
              <td>
                <input type="number" step={0.5} min={0} max={o.max_puan} disabled={salt}
                  value={o.puan_onerisi ?? ""} style={{ width: 70 }}
                  onChange={(e) => degis({
                    ...metin,
                    olcutler: olcutler.map((x, j) => (j === i ? { ...x, puan_onerisi: e.target.value === "" ? null : Number(e.target.value) } : x)),
                  })} /> / {o.max_puan}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>Ağırlıklı toplam önerisi: <b>{metin.toplam_oneri}</b> / 100 <small>(kaydedince yeniden hesaplanır)</small></p>
      <label>Öğrenciye geri bildirim
        <textarea disabled={salt} value={metin.genel_geri_bildirim}
          onChange={(e) => degis({ ...metin, genel_geri_bildirim: e.target.value })} />
      </label>
    </>
  );
}

function Liste({ ogeler }: { ogeler: string[] }) {
  if (!ogeler.length) return <p className="ipucu">Kayıtlarda belirgin bir eğilim yok.</p>;
  return <ul>{ogeler.map((x) => <li key={x}>{x}</li>)}</ul>;
}

function RaporDuzenleyici({ metin, degis, salt }: { metin: any; degis: (m: any) => void; salt: boolean }) {
  const [kopyalandi, setKopyalandi] = useState(false);
  const [onizlemeAcik, setOnizlemeAcik] = useState(salt);
  const sablonAdi = metin.sablon_adi || "Dönem İçi Genel Gelişim Şablonu";
  const kopyala = async () => {
    try {
      await navigator.clipboard.writeText(metin.veli_metni);
      setKopyalandi(true);
      setTimeout(() => setKopyalandi(false), 2000);
    } catch { /* pano izni yok */ }
  };
  const indir = () => {
    const icerik = [
      `VELİ BİLGİLENDİRME RAPORU (${metin.ogrenci})`,
      `Şablon: ${sablonAdi}`,
      "=".repeat(44),
      "",
      metin.veli_metni,
      "",
      "--- Kaynak Özet ---",
      JSON.stringify(metin.ozet, null, 2),
    ].join("\n");
    const blob = new Blob([icerik], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `veli_raporu_${metin.ogrenci}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };
  return (
    <>
      <div className="satir" style={{ justifyContent: "space-between", marginBottom: 6 }}>
        <span>Öğrenci: <b>{metin.ogrenci}</b> · <span className="rozet">{sablonAdi}</span></span>
        <button className="ikincil kucuk" type="button" onClick={() => setOnizlemeAcik(!onizlemeAcik)}>
          {onizlemeAcik ? "Düzenleme Görünümü" : "Veli Raporu Önizlemesi"}
        </button>
      </div>
      <div className="iki-sutun">
        <div><h4>Olumlu gelişmeler</h4><Liste ogeler={metin.olumlu_gelismeler} /></div>
        <div><h4>Destek alanları</h4><Liste ogeler={metin.destek_alanlari} /></div>
      </div>
      {metin.eksik_veriler.length > 0 && <><h4>Eksik veriler</h4>
        <ul>{metin.eksik_veriler.map((x: string) => <li key={x}>{x}</li>)}</ul></>}
      {onizlemeAcik ? (
        <div className="veli-onizleme-karti">
          <div className="veli-onizleme-baslik">
            <div>
              <b>VELİ BİLGİLENDİRME ÖZETİ</b>
              <div><small>Öğrenci Kodu: {metin.ogrenci} · {sablonAdi}</small></div>
            </div>
            <span className="rozet">{salt ? "Öğretmen Onaylı Önizleme" : "Taslak Önizleme"}</span>
          </div>
          <div className="veli-onizleme-metin">{metin.veli_metni}</div>
          <small className="ipucu">
            Bu belge sistem tarafından dışarıya otomatik gönderilmez; yalnızca öğretmen kontrolünde paylaşılır.
          </small>
        </div>
      ) : (
        <label>Veli metni
          <textarea rows={6} disabled={salt} value={metin.veli_metni}
            onChange={(e) => degis({ ...metin, veli_metni: e.target.value })} />
        </label>
      )}
      {salt && (
        <div className="satir">
          <button className="ikincil" onClick={kopyala}>{kopyalandi ? "Kopyalandı ✓" : "Metni kopyala"}</button>
          <button className="ikincil" onClick={indir}>Raporu indir (.txt)</button>
          <button className="ikincil" onClick={() => { setOnizlemeAcik(true); setTimeout(() => window.print(), 60); }}>
            Yazdır / PDF Kaydet
          </button>
        </div>
      )}
      <details><summary>Hesaplanan özet (kaynak veriler)</summary>
        <pre>{JSON.stringify(metin.ozet, null, 2)}</pre></details>
    </>
  );
}

function TaslakKarti({ t, yenile }: { t: Taslak; yenile: () => void }) {
  const [metin, setMetin] = useState<any>(t.taslak_metni);
  const [degisti, setDegisti] = useState(false);
  const [aciklama, setAciklama] = useState("");
  const islem = useIslem();
  const bekliyor = BEKLEYEN.includes(t.durum);

  useEffect(() => {
    setMetin(t.taslak_metni);
    setDegisti(false);
  }, [t]);

  const degis = (m: any) => { setMetin(m); setDegisti(true); };
  const karar = (durum: string) => islem.calistir(async () => {
    const govde: { durum: string; taslak_metni?: object; aciklama?: string } = { durum };
    if (degisti) govde.taslak_metni = metin;
    if (aciklama.trim()) govde.aciklama = aciklama.trim();
    const guncel = await api.taslakKarar(t.id, govde);
    setMetin(guncel.taslak_metni);
    setDegisti(false);
    setAciklama("");
    yenile();
  });

  return (
    <article className={`kart ${t.belirsiz ? "kart-belirsiz" : ""}`}>
      <header className="kart-baslik">
        <span>
          <b>#{t.id} · {GOREV_ETIKETI[t.gorev]}</b>{" "}
          <small>· {AJAN_ETIKETI[t.olusturan_ajan] ?? t.olusturan_ajan} ({t.model})</small>
        </span>
        <DurumRozeti durum={t.durum} />
      </header>
      <Uyarilar liste={t.uyarilar} />
      {t.durum !== "yetersiz_kaynak" && t.gorev === "soru" &&
        (bekliyor ? <SoruDuzenleyici metin={metin} degis={degis} /> : <SoruTaslagiGorunumu metin={metin} />)}
      {t.gorev === "degerlendirme" && <DegerlendirmeDuzenleyici metin={metin} degis={degis} salt={!bekliyor} />}
      {t.gorev === "rapor" && <RaporDuzenleyici metin={metin} degis={degis} salt={!bekliyor} />}
      {bekliyor && (
        <div className="butonlar">
          <input placeholder="Karar notu / gerekçe (isteğe bağlı)" value={aciklama}
            onChange={(e) => setAciklama(e.target.value)} style={{ flex: 1, minWidth: 200 }} />
          <button onClick={() => karar("onaylandi")} disabled={islem.mesgul}>
            {degisti ? "Düzenlemeyle onayla" : "Onayla"}</button>
          {degisti && <button className="ikincil" disabled={islem.mesgul} onClick={() => karar("duzenlendi")}>Düzenlemeyi kaydet</button>}
          <button className="tehlike" onClick={() => karar("reddedildi")} disabled={islem.mesgul}>Reddet</button>
          {t.gorev === "degerlendirme" && <small>Onay notu kesinleştirmez; not Ödevler ekranında ayrıca kesinleşir.</small>}
          {t.gorev === "rapor" && <small>Onaylanan rapor veliye otomatik gönderilmez.</small>}
        </div>
      )}
      <Hata mesaj={islem.hata} />
    </article>
  );
}

export default function OnayKuyrugu({ degisti }: { degisti?: () => void } = {}) {
  const [filtre, setFiltre] = useState("bekleyen");
  const [gorevFiltre, setGorevFiltre] = useState("tumu");
  const { veri, hata, yukle } = useVeri(() => api.taslaklar(), []);
  const yenile = () => { yukle(); degisti?.(); };
  const liste = (veri ?? []).filter((t) => {
    const durumOk = filtre === "bekleyen" ? BEKLEYEN.includes(t.durum) : filtre === "tumu" ? true : t.durum === filtre;
    const gorevOk = gorevFiltre === "tumu" ? true : t.gorev === gorevFiltre;
    return durumOk && gorevOk;
  });

  return (
    <Bolum baslik="Onay Kuyruğu" sag={
      <div className="satir">
        <select value={gorevFiltre} onChange={(e) => setGorevFiltre(e.target.value)}>
          <option value="tumu">Tüm görevler</option>
          <option value="soru">Soru taslakları</option>
          <option value="degerlendirme">Değerlendirme taslakları</option>
          <option value="rapor">Veli raporları</option>
        </select>
        <select value={filtre} onChange={(e) => setFiltre(e.target.value)}>
          <option value="bekleyen">Bekleyenler</option>
          <option value="onaylandi">Onaylananlar</option>
          <option value="reddedildi">Reddedilenler</option>
          <option value="yetersiz_kaynak">Yetersiz kaynak</option>
          <option value="tumu">Tümü</option>
        </select>
      </div>}>
      <Hata mesaj={hata} />
      {liste.length === 0 && <p>Bu filtrede taslak yok.</p>}
      {liste.map((t) => <TaslakKarti key={`${t.id}-${t.durum}`} t={t} yenile={yenile} />)}
    </Bolum>
  );
}
