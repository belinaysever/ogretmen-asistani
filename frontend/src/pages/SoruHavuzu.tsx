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

function SoruKarti({
  s,
  yenile,
  secili,
  secimDegistir,
}: {
  s: Soru;
  yenile: () => void;
  secili: boolean;
  secimDegistir: (id: number) => void;
}) {
  const [mod, setMod] = useState<"gor" | "duzenle" | "surum">("gor");
  const islem = useIslem();
  return (
    <li className={s.aktif ? "" : "soluk"}>
      {mod === "duzenle" ? <SoruDuzenle s={s} bitti={() => { setMod("gor"); yenile(); }} /> : (
        <>
          <div className="satir" style={{ alignItems: "flex-start", justifyContent: "space-between" }}>
            <p style={{ margin: "0 0 6px", flex: 1 }}>
              {s.aktif && (
                <input
                  type="checkbox"
                  checked={secili}
                  onChange={() => secimDegistir(s.id)}
                  title="Sınav kağıdına dahil et"
                  style={{ marginRight: 8, accentColor: "var(--bordo)" }}
                />
              )}
              <b>{s.metin}</b>{" "}
              <span className="rozet">{SORU_TURU_ETIKETI[s.soru_turu] ?? s.soru_turu}</span>{" "}
              <span className="rozet">{ZORLUK_ETIKETI[s.zorluk] ?? s.zorluk}</span>{" "}
              <small>· v{s.surum}{!s.aktif && " · arşiv"}</small>
            </p>
          </div>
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

function SinavKagidiOnizleme({
  sorular,
  varsayilanBaslik,
  kapat,
}: {
  sorular: Soru[];
  varsayilanBaslik: string;
  kapat: () => void;
}) {
  const [baslik, setBaslik] = useState(varsayilanBaslik);
  const [gorunum, setGorunum] = useState<"ogrenci" | "anahtar">("ogrenci");
  const puanBasina = sorular.length > 0 ? Math.round((100 / sorular.length) * 10) / 10 : 0;

  return (
    <div className="sinav-onizleme-kapsayici">
      <div className="satir sinav-arac-cubugu print-gizle" style={{ justifyContent: "space-between" }}>
        <div className="satir" style={{ flex: 1 }}>
          <input
            value={baslik}
            onChange={(e) => setBaslik(e.target.value)}
            placeholder="Sınav / çalışma kağıdı başlığı"
            style={{ minWidth: 260, flex: 1 }}
          />
          <button
            type="button"
            className={gorunum === "ogrenci" ? "kucuk" : "ikincil kucuk"}
            onClick={() => setGorunum("ogrenci")}
          >
            Öğrenci Sınav Kağıdı
          </button>
          <button
            type="button"
            className={gorunum === "anahtar" ? "kucuk" : "ikincil kucuk"}
            onClick={() => setGorunum("anahtar")}
          >
            Cevap Anahtarı &amp; Kaynaklar
          </button>
        </div>
        <div className="satir">
          <button type="button" className="yesil-buton kucuk" onClick={() => window.print()}>
            Yazdır / PDF Kaydet
          </button>
          <button type="button" className="ikincil kucuk" onClick={kapat}>
            Önizlemeyi Kapat
          </button>
        </div>
      </div>

      <div className="sinav-kagidi-belge">
        <header className="sinav-kagidi-ust">
          <div>
            <h3 style={{ margin: 0 }}>{baslik || varsayilanBaslik}</h3>
            <small>
              {gorunum === "ogrenci"
                ? `Toplam ${sorular.length} soru · Her soru ${puanBasina} puandır`
                : `Öğretmen Cevap Anahtarı ve RAG Kaynak Doğrulama Dökümü (${sorular.length} soru)`}
            </small>
          </div>
          {gorunum === "ogrenci" ? (
            <div className="sinav-ogrenci-bilgi">
              <div>Adı Soyadı: ....................................................</div>
              <div>Sınıf / No: ........................... &nbsp; Puan: ..........</div>
            </div>
          ) : (
            <span className="rozet rozet-onaylandi">Öğretmen Nüshası</span>
          )}
        </header>

        <ol className="sinav-sorulari">
          {sorular.map((s, idx) => (
            <li key={s.id} className="sinav-soru-oge">
              <div className="sinav-soru-metin">
                <b>{idx + 1}.</b> {s.metin}{" "}
                {gorunum === "anahtar" && (
                  <small className="soluk">
                    ({ZORLUK_ETIKETI[s.zorluk] ?? s.zorluk} · v{s.surum})
                  </small>
                )}
              </div>

              {gorunum === "ogrenci" ? (
                s.secenekler.length > 0 ? (
                  <ul className="sinav-siklar">
                    {s.secenekler.map((opt, j) => (
                      <li key={j}>
                        <b>{String.fromCharCode(65 + j)})</b> {opt}
                      </li>
                    ))}
                  </ul>
                ) : s.soru_turu === "dogru_yanlis" ? (
                  <div className="sinav-dy">( &nbsp; ) Doğru &nbsp;&nbsp;&nbsp;&nbsp; ( &nbsp; ) Yanlış</div>
                ) : (
                  <div className="sinav-acik-alan">
                    <div className="cevap-cizgisi" />
                    <div className="cevap-cizgisi" />
                    <div className="cevap-cizgisi" />
                  </div>
                )
              ) : (
                <div className="sinav-anahtar-kutu">
                  <div>
                    <b>Doğru Cevap:</b>{" "}
                    {s.secenekler.length > 0
                      ? (() => {
                          const sira = s.secenekler.findIndex((o) => o === s.cevap);
                          return sira >= 0 ? `${String.fromCharCode(65 + sira)}) ${s.cevap}` : s.cevap;
                        })()
                      : s.cevap}
                  </div>
                  <div>
                    <small>
                      <b>Kaynak Atfı:</b> {s.kaynak.dosya_adi} · Sayfa {s.kaynak.sayfa} · Belge v{s.kaynak.surum}
                    </small>
                  </div>
                </div>
              )}
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}

export default function SoruHavuzu({
  dersId,
  dersAdi,
  sinif,
}: {
  dersId: number;
  dersAdi?: string;
  sinif?: number;
}) {
  const [arsiv, setArsiv] = useState(false);
  const [aramaGirdi, setAramaGirdi] = useState("");
  const [ragSorgu, setRagSorgu] = useState("");
  const [zorluk, setZorluk] = useState("tumu");
  const [secilenler, setSecilenler] = useState<number[]>([]);
  const [sinavAcik, setSinavAcik] = useState(false);
  const { veri, hata, yukle } = useVeri(() => api.sorular(dersId, arsiv, ragSorgu), [dersId, arsiv, ragSorgu]);

  const liste = (veri ?? []).filter((s) => {
    const metinOk = ragSorgu
      ? true
      : (!aramaGirdi.trim() || s.metin.toLowerCase().includes(aramaGirdi.trim().toLowerCase()));
    const zorlukOk = zorluk === "tumu" || s.zorluk === zorluk;
    return metinOk && zorlukOk;
  });

  const aktifListe = liste.filter((s) => s.aktif);
  const sinavSorulari = secilenler.length > 0
    ? aktifListe.filter((s) => secilenler.includes(s.id))
    : aktifListe;

  const secimDegistir = (id: number) => {
    setSecilenler((onceki) => (onceki.includes(id) ? onceki.filter((x) => x !== id) : [...onceki, id]));
  };

  const disariAktar = () => {
    const hedef = sinavSorulari.length > 0 ? sinavSorulari : liste;
    const satirlar = hedef.map((s, i) => {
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

  const varsayilanSinavBasligi = `${sinif ? `${sinif}. Sınıf ` : ""}${dersAdi || "Ders"} Konu Değerlendirme Sınavı`;

  return (
    <Bolum baslik="Soru Havuzu (RAG Destekli & Sürümlü)" sag={
      <div className="satir print-gizle">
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
        {aktifListe.length > 0 && (
          <button className="yesil-buton kucuk" type="button" onClick={() => setSinavAcik((v) => !v)}>
            {sinavAcik
              ? "Sınav Kağıdını Gizle"
              : `Sınav Kağıdı / PDF (${secilenler.length > 0 ? secilenler.length : aktifListe.length})`}
          </button>
        )}
        {secilenler.length > 0 && (
          <button className="ikincil kucuk" type="button" onClick={() => setSecilenler([])}>
            Seçimi Temizle ({secilenler.length})
          </button>
        )}
        {liste.length > 0 && <button className="ikincil kucuk" onClick={disariAktar}>Dışa aktar (.txt)</button>}
      </div>}>
      <Hata mesaj={hata} />
      {sinavAcik && sinavSorulari.length > 0 && (
        <SinavKagidiOnizleme
          sorular={sinavSorulari}
          varsayilanBaslik={varsayilanSinavBasligi}
          kapat={() => setSinavAcik(false)}
        />
      )}
      {liste.length === 0 && <p>Bu kritere uygun onaylanmış soru yok.</p>}
      <ol className={`soru-listesi ${sinavAcik ? "print-gizle" : ""}`}>
        {liste.map((s) => (
          <SoruKarti
            key={s.id}
            s={s}
            yenile={yukle}
            secili={secilenler.includes(s.id)}
            secimDegistir={secimDegistir}
          />
        ))}
      </ol>
    </Bolum>
  );
}
