import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, Ders, Kullanici, Saglik, oturumAyarla, oturumDusunce, oturumVar } from "./api/client";
import { Bolum, Hata, useIslem } from "./components/ortak";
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
  ["ozet", "Genel Bakış"],
  ["onay", "Onay Kuyruğu"],
  ["soru", "Soru Üret"],
  ["havuz", "Soru Havuzu"],
  ["belgeler", "Ders Belgeleri"],
  ["odevler", "Ödevler"],
  ["ogrenciler", "Öğrenciler"],
  ["denetim", "Denetim"],
] as const;
type Sayfa = (typeof OGRETMEN_SAYFALARI)[number][0];
const GECERLI_SAYFALAR = new Set<string>(OGRETMEN_SAYFALARI.map(([k]) => k));

function hashdenSayfa(): Sayfa {
  if (typeof window === "undefined") return "ozet";
  const temiz = window.location.hash.replace(/^#/, "");
  return GECERLI_SAYFALAR.has(temiz) ? (temiz as Sayfa) : "ozet";
}

const ROL_ADI: Record<string, string> = {
  ogretmen: "Öğretmen",
  ogrenci: "Öğrenci",
  yonetici: "Yönetici",
};

function DurumCubugu({ saglik, hata }: { saglik: Saglik | null; hata: boolean }) {
  if (hata) return <div className="durum-cubugu"><span className="durum-hap hata-hap">Sunucu bağlantısı yok</span></div>;
  if (!saglik) return <div className="durum-cubugu"><span className="durum-hap">Bağlanıyor…</span></div>;
  return (
    <div className="durum-cubugu">
      <span className="durum-hap ok">● Sistem Aktif</span>
      <span className="durum-hap pembe-hap">
        Model: {saglik.model && saglik.model !== saglik.llm ? `${saglik.llm} · ${saglik.model}` : saglik.llm}
      </span>
      <span className="durum-hap">Arama: {saglik.arama}</span>
    </div>
  );
}

function SifrePaneli({ kapat }: { kapat: () => void }) {
  const [mevcut, setMevcut] = useState("");
  const [yeni, setYeni] = useState("");
  const [basarili, setBasarili] = useState(false);
  const islem = useIslem();

  const gonder = (e: FormEvent) => {
    e.preventDefault();
    islem.calistir(async () => {
      await api.sifreDegistir(mevcut, yeni);
      setBasarili(true);
      setMevcut("");
      setYeni("");
    });
  };

  return (
    <Bolum baslik="Şifre Değiştir" sag={<button className="ikincil kucuk" onClick={kapat}>Kapat</button>}>
      <form className="satir" onSubmit={gonder}>
        <input
          type="password"
          placeholder="Mevcut şifre"
          value={mevcut}
          onChange={(e) => { setMevcut(e.target.value); setBasarili(false); }}
        />
        <input
          type="password"
          placeholder="Yeni şifre (en az 6 karakter)"
          value={yeni}
          onChange={(e) => { setYeni(e.target.value); setBasarili(false); }}
        />
        <button disabled={!mevcut || yeni.length < 6 || islem.mesgul}>
          {islem.mesgul ? "Güncelleniyor…" : "Şifreyi Güncelle"}
        </button>
      </form>
      {basarili && <p className="basari" style={{ marginTop: 8 }}>Şifreniz başarıyla güncellendi.</p>}
      <Hata mesaj={islem.hata} />
    </Bolum>
  );
}

function YeniDersPaneli({ eklendi, kapat }: { eklendi: (d: Ders) => void; kapat: () => void }) {
  const [ad, setAd] = useState("");
  const [sinif, setSinif] = useState(5);
  const islem = useIslem();

  const gonder = (e: FormEvent) => {
    e.preventDefault();
    islem.calistir(async () => {
      const yeni = await api.dersOlustur({ ad, sinif });
      eklendi(yeni);
    });
  };

  return (
    <Bolum baslik="Yeni Ders Oluştur" sag={<button className="ikincil kucuk" onClick={kapat}>Kapat</button>}>
      <form className="satir" onSubmit={gonder}>
        <input
          placeholder="Ders adı (ör. Sosyal Bilgiler)"
          value={ad}
          onChange={(e) => setAd(e.target.value)}
        />
        <select value={sinif} onChange={(e) => setSinif(Number(e.target.value))}>
          {[5, 6, 7, 8, 9, 10, 11, 12].map((s) => (
            <option key={s} value={s}>{s}. sınıf</option>
          ))}
        </select>
        <button className="yesil-buton" disabled={ad.trim().length < 2 || islem.mesgul}>
          {islem.mesgul ? "Oluşturuluyor…" : "Dersi Kaydet"}
        </button>
      </form>
      <Hata mesaj={islem.hata} />
    </Bolum>
  );
}

export default function App() {
  const [saglik, setSaglik] = useState<Saglik | null>(null);
  const [saglikHata, setSaglikHata] = useState(false);
  const [kullanici, setKullanici] = useState<Kullanici | null>(null);
  const [hazir, setHazir] = useState(false);
  const [dersler, setDersler] = useState<Ders[]>([]);
  const [dersId, setDersId] = useState<number | null>(null);
  const [sayfa, setSayfaState] = useState<Sayfa>(() => hashdenSayfa());
  const [bekleyenSayisi, setBekleyenSayisi] = useState<number>(0);
  const [sifrePanelAcik, setSifrePanelAcik] = useState(false);
  const [yeniDersAcik, setYeniDersAcik] = useState(false);

  const setSayfa = useCallback((yeni: Sayfa) => {
    setSayfaState(yeni);
    if (typeof window !== "undefined" && window.location.hash !== `#${yeni}`) {
      window.history.pushState(null, "", `#${yeni}`);
    }
  }, []);

  const bekleyenYukle = useCallback(() => {
    api.ozet().then((o) => setBekleyenSayisi(o.bekleyen_taslak)).catch(() => {});
  }, []);

  useEffect(() => {
    const senkronla = () => setSayfaState(hashdenSayfa());
    window.addEventListener("popstate", senkronla);
    window.addEventListener("hashchange", senkronla);
    return () => {
      window.removeEventListener("popstate", senkronla);
      window.removeEventListener("hashchange", senkronla);
    };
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
    const baslangic = hashdenSayfa();
    setSayfaState(baslangic);
    if (kullanici.rol === "ogretmen" && window.location.hash !== `#${baslangic}`) {
      window.history.replaceState(null, "", `#${baslangic}`);
    }
    setSifrePanelAcik(false);
    setYeniDersAcik(false);
    api.dersler().then((d) => { setDersler(d); setDersId(d[0]?.id ?? null); }).catch(() => setDersler([]));
    if (kullanici.rol === "ogretmen") bekleyenYukle();
  }, [kullanici, bekleyenYukle]);

  useEffect(() => {
    if (kullanici?.rol === "ogretmen") bekleyenYukle();
  }, [sayfa, kullanici, bekleyenYukle]);

  const cikis = () => {
    oturumAyarla(null);
    setKullanici(null);
    setBekleyenSayisi(0);
    if (typeof window !== "undefined" && window.location.hash) {
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
    }
  };

  if (!hazir) return null;
  if (!kullanici) {
    return <Giris girdi={setKullanici} saglik={saglik} saglikHata={saglikHata} />;
  }
  const onayaGit = () => setSayfa("onay");
  const aktifDers = dersler.find((d) => d.id === dersId);

  return (
    <main>
      <header className="ust">
        <div>
          <h1>Öğretmen Asistanı</h1>
          <DurumCubugu saglik={saglik} hata={saglikHata} />
        </div>
        <div className="oturum-bilgi">
          <span className="kullanici-rozet">
            <strong>{kullanici.ad}</strong>
            <small>· {ROL_ADI[kullanici.rol] ?? kullanici.rol}</small>
          </span>
          <button className="ikincil kucuk" onClick={() => setSifrePanelAcik((v) => !v)}>Şifre</button>
          <button className="ikincil kucuk" onClick={cikis}>Çıkış Yap</button>
        </div>
      </header>

      {sifrePanelAcik && <SifrePaneli kapat={() => setSifrePanelAcik(false)} />}

      {kullanici?.rol === "ogretmen" && (
        <>
          <nav className="sekmeler">
            {OGRETMEN_SAYFALARI.map(([k, ad]) => (
              <button key={k} className={sayfa === k ? "aktif" : ""} onClick={() => setSayfa(k)}>
                {ad}
                {k === "onay" && bekleyenSayisi > 0 && <span className="sayac-rozet">{bekleyenSayisi}</span>}
              </button>
            ))}
            <div className="ders-secici-kutu">
              {dersler.length > 0 && (
                <>
                  <span>Aktif Ders:</span>
                  <select className="ders-secici" value={dersId ?? ""} onChange={(e) => setDersId(Number(e.target.value))}>
                    {dersler.map((d) => <option key={d.id} value={d.id}>{d.ad} ({d.sinif}. sınıf)</option>)}
                  </select>
                </>
              )}
              <button className="ikincil kucuk" onClick={() => setYeniDersAcik((v) => !v)}>
                {yeniDersAcik ? "İptal" : "+ Ders"}
              </button>
            </div>
          </nav>

          {yeniDersAcik && (
            <YeniDersPaneli
              kapat={() => setYeniDersAcik(false)}
              eklendi={(d) => {
                setDersler((onceki) => [...onceki, d]);
                setDersId(d.id);
                setYeniDersAcik(false);
                bekleyenYukle();
              }}
            />
          )}

          {sayfa === "ozet" && <Ozet git={setSayfa} />}
          {sayfa === "onay" && <OnayKuyrugu degisti={bekleyenYukle} />}
          {sayfa === "denetim" && <Denetim />}
          {dersId !== null && (
            <div key={dersId}>
              {sayfa === "soru" && <SoruUret dersId={dersId} onayaGit={onayaGit} />}
              {sayfa === "havuz" && <SoruHavuzu dersId={dersId} dersAdi={aktifDers?.ad} sinif={aktifDers?.sinif} />}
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
