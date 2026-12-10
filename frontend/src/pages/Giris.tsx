import { FormEvent, useState } from "react";
import { api, Kullanici, Saglik, oturumAyarla } from "../api/client";
import { Hata } from "../components/ortak";

export default function Giris({
  girdi,
  saglik,
  saglikHata,
}: {
  girdi: (k: Kullanici) => void;
  saglik: Saglik | null;
  saglikHata: boolean;
}) {
  const [ad, setAd] = useState("");
  const [sifre, setSifre] = useState("");
  const [sifreAcik, setSifreAcik] = useState(false);
  const [kalici, setKalici] = useState(true);
  const [hata, setHata] = useState<string | null>(null);
  const [mesgul, setMesgul] = useState(false);

  const gonder = async (e: FormEvent) => {
    e.preventDefault();
    const temizAd = ad.trim();
    if (!temizAd || !sifre) return;
    setMesgul(true);
    setHata(null);
    try {
      const r = await api.giris(temizAd, sifre);
      oturumAyarla(r.token, kalici);
      girdi(r.kullanici);
    } catch (e: any) {
      setHata(String(e.message ?? e).replace(/^\d+ · /, ""));
    } finally {
      setMesgul(false);
    }
  };

  return (
    <div className="giris-sahne">
      <div className="giris-panel">
        <section className="giris-vitrin">
          <div>
            <span className="kurum-etiket">Eğitim Karar Destek Platformu</span>
            <h1>Öğretmen Asistanı &amp; Akıllı Öğrenci Takip Sistemi</h1>
            <p className="vitrin-aciklama">
              Müfredat belgelerine dayalı içerik üretimi, ölçüt temelli ödev analizi ve veri minimizasyonlu öğrenci
              gelişim takibi için öğretmen denetimli çalışma ortamı.
            </p>
          </div>

          <div className="vitrin-ilkeler">
            <div className="vitrin-ilke">
              <span className="ilke-nokta yesil" />
              <div>
                <strong>Kaynak Doğrulamalı İçerik</strong>
                <span>Her soru belge, sürüm ve sayfa numarasına doğrudan bağlanır.</span>
              </div>
            </div>
            <div className="vitrin-ilke">
              <span className="ilke-nokta pembe" />
              <div>
                <strong>Rubrik ve Öğretmen Onayı</strong>
                <span>Kanıt destekli değerlendirme; nihai karar ve not yetkisi öğretmendedir.</span>
              </div>
            </div>
            <div className="vitrin-ilke">
              <span className="ilke-nokta bordo" />
              <div>
                <strong>Gizlilik ve Denetim İzi</strong>
                <span>Rol bazlı izolasyon, kişisel veri koruması ve kayıtlı işlem geçmişi.</span>
              </div>
            </div>
          </div>
          <div className="vitrin-alt">
            <span className={`sistem-nokta ${saglikHata ? "kapali" : ""}`} />
            <span>
              {saglikHata
                ? "Sunucu bağlantısı kurulamadı"
                : saglik
                  ? `Sistem Aktif · ${saglik.model ?? saglik.llm} · Arama: ${saglik.arama}`
                  : "Sistem durumu kontrol ediliyor…"}
            </span>
          </div>
        </section>

        <section className="giris-form-alani">
          <div className="giris-form-baslik">
            <h2>Kurumsal Giriş</h2>
            <p>Yetkili kullanıcı adı ve şifrenizle oturum açın.</p>
          </div>

          <form className="giris-formu" onSubmit={gonder}>
            <label className="alan-etiket">
              Kullanıcı Adı
              <input
                autoFocus
                autoComplete="username"
                value={ad}
                onChange={(e) => setAd(e.target.value)}
                placeholder="Kullanıcı adınızı girin"
              />
            </label>

            <label className="alan-etiket">
              Şifre
              <div className="sifre-kutu">
                <input
                  type={sifreAcik ? "text" : "password"}
                  autoComplete="current-password"
                  value={sifre}
                  onChange={(e) => setSifre(e.target.value)}
                  placeholder="Şifrenizi girin"
                />
                <button
                  type="button"
                  className="sifre-goster"
                  tabIndex={-1}
                  onClick={() => setSifreAcik((v) => !v)}
                >
                  {sifreAcik ? "Gizle" : "Göster"}
                </button>
              </div>
            </label>

            <label className="oturum-secenek">
              <input type="checkbox" checked={kalici} onChange={(e) => setKalici(e.target.checked)} />
              <span>Bu cihazda oturumu açık tut</span>
            </label>

            <button className="giris-buton" disabled={!ad.trim() || !sifre || mesgul}>
              {mesgul ? "Doğrulanıyor…" : "Oturum Aç"}
            </button>

            <Hata mesaj={hata} />
          </form>

          <div className="hesap-gecis">
            <p className="ipucu">
              Oturumlar imzalı anahtar ve rol tabanlı erişim denetimiyle korunur. Hesap veya erişim işlemleri için
              kurum yöneticinize başvurun.
            </p>
          </div>
        </section>
      </div>
    </div>
  );
}
