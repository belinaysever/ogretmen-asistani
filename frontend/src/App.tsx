import { useCallback, useEffect, useState } from "react";
import { api, Ders, Kullanici, Saglik, oturumAyarla, oturumDusunce, oturumVar } from "./api/client";
import Belgeler from "./pages/Belgeler";
import Denetim from "./pages/Denetim";
import Giris from "./pages/Giris";
import Odevler from "./pages/Odevler";
import OgrenciOdevleri from "./pages/OgrenciOdevleri";
import Ogrenciler from "./pages/Ogrenciler";
import OnayKuyrugu from "./pages/OnayKuyrugu";
import Ozet from "./pages/Ozet";
import SoruHavuzu from "./pages/SoruHavuzu";
import SoruUret from "./pages/SoruUret";

const OGRETMEN_SAYFALARI = [
  ["ozet", "Genel bakış"],
  ["onay", "Onay kuyruğu"],
  ["soru", "Soru üret"],
  ["havuz", "Soru havuzu"],
  ["belgeler", "Ders belgeleri"],
  ["odevler", "Ödevler"],
  ["ogrenciler", "Öğrenciler"],
  ["denetim", "Denetim"],
] as const;
type Sayfa = (typeof OGRETMEN_SAYFALARI)[number][0];

function DurumCubugu({ saglik, hata }: { saglik: Saglik | null; hata: boolean }) {
  if (hata) return <div className="durum-cubugu"><span className="durum-hap hata-hap">API&apos;ye ulaşılamadı</span></div>;
  if (!saglik) return <div className="durum-cubugu"><span className="durum-hap">Bağlanıyor…</span></div>;
  return (
    <div className="durum-cubugu">
      <span className="durum-hap ok">● API {saglik.durum}</span>
      <span className="durum-hap">Model: {saglik.llm}{saglik.model && saglik.model !== saglik.llm ? ` (${saglik.model})` : ""}</span>
      {saglik.yedek_aktif && <span className="durum-hap">Güvenli yedek açık</span>}
      <span className="durum-hap">RAG: {saglik.arama}</span>
    </div>
  );
}

export default function App() {
  const [saglik, setSaglik] = useState<Saglik | null>(null);
  const [saglikHata, setSaglikHata] = useState(false);
  const [kullanici, setKullanici] = useState<Kullanici | null>(null);
  const [hazir, setHazir] = useState(false);
  const [dersler, setDersler] = useState<Ders[]>([]);
  const [dersId, setDersId] = useState<number | null>(null);
  const [sayfa, setSayfa] = useState<Sayfa>("ozet");
  const [bekleyenSayisi, setBekleyenSayisi] = useState<number>(0);

  const bekleyenYukle = useCallback(() => {
    api.ozet().then((o) => setBekleyenSayisi(o.bekleyen_taslak)).catch(() => {});
  }, []);

  useEffect(() => {
    oturumDusunce(() => setKullanici(null));
    api.saglik().then((s) => { setSaglik(s); setSaglikHata(false); })
      .catch(() => setSaglikHata(true));
    (oturumVar() ? api.ben().then(setKullanici).catch(() => oturumAyarla(null)) : Promise.resolve())
      .finally(() => setHazir(true));
  }, []);

  useEffect(() => {
    if (!kullanici) return;
    setSayfa("ozet");
    api.dersler().then((d) => { setDersler(d); setDersId(d[0]?.id ?? null); }).catch(() => setDersler([]));
    if (kullanici.rol === "ogretmen") bekleyenYukle();
  }, [kullanici, bekleyenYukle]);

  useEffect(() => {
    if (kullanici?.rol === "ogretmen") bekleyenYukle();
  }, [sayfa, kullanici, bekleyenYukle]);

  const cikis = () => { oturumAyarla(null); setKullanici(null); setBekleyenSayisi(0); };

  if (!hazir) return null;
  if (!kullanici) {
    return (
      <>
        <Giris girdi={setKullanici} />
        <p className="ipucu ortali">
          {saglikHata
            ? "API'ye ulaşılamadı — sunucunun çalıştığını kontrol edin."
            : saglik
              ? `API ${saglik.durum} · Model: ${saglik.llm}${saglik.model && saglik.model !== saglik.llm ? ` (${saglik.model})` : ""} · RAG: ${saglik.arama}`
              : "Bağlanıyor…"}
        </p>
      </>
    );
  }
  const onayaGit = () => setSayfa("onay");

  return (
    <main>
      <header className="ust">
        <div>
          <h1>Öğretmen Asistanı</h1>
          <DurumCubugu saglik={saglik} hata={saglikHata} />
        </div>
        <div className="oturum-bilgi">
          <span>{kullanici.ad} <small>({kullanici.rol})</small></span>
          <button className="ikincil kucuk" onClick={cikis}>Çıkış</button>
        </div>
      </header>

      {kullanici?.rol === "ogretmen" && (
        <>
          <nav className="sekmeler">
            {OGRETMEN_SAYFALARI.map(([k, ad]) => (
              <button key={k} className={sayfa === k ? "aktif" : ""} onClick={() => setSayfa(k)}>
                {ad}
                {k === "onay" && bekleyenSayisi > 0 && <span className="sayac-rozet">{bekleyenSayisi}</span>}
              </button>
            ))}
            {!["ozet", "onay", "denetim"].includes(sayfa) && (
              <select className="ders-secici" value={dersId ?? ""} onChange={(e) => setDersId(Number(e.target.value))}>
                {dersler.map((d) => <option key={d.id} value={d.id}>{d.ad} ({d.sinif}. sınıf)</option>)}
              </select>
            )}
          </nav>
          {sayfa === "ozet" && <Ozet git={setSayfa} />}
          {sayfa === "onay" && <OnayKuyrugu degisti={bekleyenYukle} />}
          {sayfa === "denetim" && <Denetim />}
          {dersId !== null && (
            <div key={dersId}>
              {sayfa === "soru" && <SoruUret dersId={dersId} onayaGit={onayaGit} />}
              {sayfa === "havuz" && <SoruHavuzu dersId={dersId} />}
              {sayfa === "belgeler" && <Belgeler dersId={dersId} />}
              {sayfa === "odevler" && <Odevler dersId={dersId} onayaGit={onayaGit} />}
              {sayfa === "ogrenciler" && <Ogrenciler dersId={dersId} onayaGit={onayaGit} />}
            </div>
          )}
        </>
      )}
      {kullanici?.rol === "ogrenci" && <OgrenciOdevleri />}
      {kullanici?.rol === "yonetici" && <Denetim />}
    </main>
  );
}
