import { FormEvent, useEffect, useState } from "react";
import { api, Kullanici, oturumAyarla } from "../api/client";
import { Hata } from "../components/ortak";

export default function Giris({ girdi }: { girdi: (k: Kullanici) => void }) {
  const [ad, setAd] = useState("");
  const [sifre, setSifre] = useState("");
  const [hata, setHata] = useState<string | null>(null);
  const [mesgul, setMesgul] = useState(false);
  const [demo, setDemo] = useState<{ kullanici_adi: string; ad: string; rol: string }[]>([]);

  useEffect(() => { api.demoHesaplar().then(setDemo).catch(() => setDemo([])); }, []);

  const girisYap = async (kadi: string, parola: string) => {
    setMesgul(true);
    setHata(null);
    try {
      const r = await api.giris(kadi, parola);
      oturumAyarla(r.token);
      girdi(r.kullanici);
    } catch (e: any) {
      setHata(String(e.message ?? e).replace(/^\d+ · /, ""));
    } finally {
      setMesgul(false);
    }
  };

  const gonder = async (e: FormEvent) => {
    e.preventDefault();
    await girisYap(ad, sifre);
  };

  return (
    <div className="giris-kap">
      <form className="bolum form giris" onSubmit={gonder}>
        <h1>Öğretmen Asistanı</h1>
        <p className="giris-alt">
          Akıllı Öğrenci Takip Sistemi · Kaynaklı RAG ve Öğretmen Onaylı Üç Ajan
        </p>
        <label>Kullanıcı adı
          <input autoFocus autoComplete="username" value={ad} onChange={(e) => setAd(e.target.value)}
            placeholder="ör. ayse" />
        </label>
        <label>Şifre
          <input type="password" autoComplete="current-password" value={sifre} onChange={(e) => setSifre(e.target.value)}
            placeholder="••••••••" />
        </label>
        <button disabled={!ad || !sifre || mesgul}>{mesgul ? "Giriş yapılıyor…" : "Giriş yap"}</button>
        <Hata mesaj={hata} />
        {demo.length > 0 && (
          <div className="demo-kutu">
            <p className="ipucu" style={{ marginBottom: 8 }}>
              <b>Hızlı demo girişi</b> (tıklayıp doğrudan giriş yapın · şifre: <code>demo1234</code>):
            </p>
            <div className="satir">
              {demo.map((d) => (
                <button type="button" key={d.kullanici_adi} className="ikincil kucuk" disabled={mesgul}
                  title={d.ad}
                  onClick={() => { setAd(d.kullanici_adi); setSifre("demo1234"); girisYap(d.kullanici_adi, "demo1234"); }}>
                  {d.kullanici_adi} <small>({d.rol})</small>
                </button>
              ))}
            </div>
          </div>
        )}
      </form>
    </div>
  );
}
