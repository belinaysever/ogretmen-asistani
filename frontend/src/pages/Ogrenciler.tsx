import { useEffect, useState } from "react";
import { api } from "../api/client";
import { Bolum, Hata, useIslem, useVeri } from "../components/ortak";

const TUR_ETIKET: Record<string, string> = {
  not: "Not",
  teslim: "Ödev Teslimi",
  gozlem: "Öğretmen Gözlemi",
};

function degerGoster(tur: string, deger: string) {
  if (tur === "teslim") {
    return deger === "gec"
      ? <span className="rozet rozet-reddedildi">Geç Teslim</span>
      : <span className="rozet rozet-onaylandi">Zamanında</span>;
  }
  if (tur === "not") {
    return <strong>{deger} puan</strong>;
  }
  return deger;
}

export default function Ogrenciler({ dersId, onayaGit }: { dersId: number; onayaGit: () => void }) {
  const { veri: ogrenciler, hata, yukle: ogrenciYukle } = useVeri(() => api.ogrenciler(dersId), [dersId]);
  const { veri: sablonlar } = useVeri(() => api.raporSablonlari(), []);
  const [secili, setSecili] = useState<number | null>(null);
  const [arama, setArama] = useState("");
  const [sablon, setSablon] = useState("genel_gelisim");

  useEffect(() => {
    if (ogrenciler && ogrenciler.length > 0 && (secili === null || !ogrenciler.some((o) => o.id === secili))) {
      setSecili(ogrenciler[0].id);
    }
  }, [ogrenciler, secili]);

  const { veri: kayit, yukle: kayitYukle } = useVeri(
    () => (secili ? api.kayitlar(secili) : Promise.resolve(null)),
    [secili],
  );
  const islem = useIslem();
  const gozlemIslem = useIslem();
  const kayitIslem = useIslem();
  const [olusan, setOlusan] = useState<number | null>(null);
  const [gozlem, setGozlem] = useState("");
  const [yeniKimlik, setYeniKimlik] = useState("");

  const filtrelenmis = (ogrenciler ?? []).filter((o) =>
    !arama.trim() || o.takma_kimlik.toLowerCase().includes(arama.trim().toLowerCase()),
  );

  return (
    <div className="iki-sutun genis-sag">
      <Bolum baslik={`Öğrenciler (${ogrenciler?.length ?? 0})`}>
        <Hata mesaj={hata ?? kayitIslem.hata} />
        <div className="satir" style={{ marginBottom: 8 }}>
          <input
            placeholder="Yeni kod (ör. OGR-031)"
            value={yeniKimlik}
            onChange={(e) => setYeniKimlik(e.target.value)}
            style={{ flex: 1, minWidth: 120 }}
          />
          <button
            className="yesil-buton kucuk"
            disabled={yeniKimlik.trim().length < 3 || kayitIslem.mesgul}
            onClick={() =>
              kayitIslem.calistir(async () => {
                const eklenen = await api.ogrenciEkle(dersId, yeniKimlik);
                setYeniKimlik("");
                ogrenciYukle();
                setSecili(eklenen.id);
              })
            }
          >
            + Kaydet
          </button>
        </div>
        <input
          placeholder="Öğrenci ara (ör. OGR-001)…"
          value={arama}
          onChange={(e) => setArama(e.target.value)}
          style={{ width: "100%" }}
        />
        <ul className="liste">
          {filtrelenmis.map((o) => (
            <li key={o.id}>
              <button
                className={o.id === secili ? "aktif" : "ikincil"}
                onClick={() => { setSecili(o.id); setOlusan(null); }}
              >
                <span>{o.takma_kimlik}</span>
                <small>{o.kayit_sayisi} kayıt</small>
              </button>
            </li>
          ))}
        </ul>
      </Bolum>

      <Bolum
        baslik={kayit ? `${kayit.takma_kimlik} Gelişim Kayıtları` : "Öğrenci Seçin"}
        sag={
          secili && (
            <div className="satir">
              <select
                value={sablon}
                onChange={(e) => setSablon(e.target.value)}
                title="Veli bilgilendirme rapor şablonu"
              >
                {(sablonlar ?? [
                  { kod: "genel_gelisim", ad: "Dönem İçi Genel Gelişim Şablonu" },
                  { kod: "odev_katilim", ad: "Ödev ve Ders Katılımı Odaklı Şablon" },
                  { kod: "destek_isbirligi", ad: "Destek ve Veli İş Birliği Şablonu" },
                ]).map((s) => (
                  <option key={s.kod} value={s.kod}>{s.ad}</option>
                ))}
              </select>
              <button
                disabled={islem.mesgul}
                onClick={() => islem.calistir(async () => setOlusan((await api.raporTaslagi(secili, sablon)).id))}
              >
                {islem.mesgul ? "Hazırlanıyor…" : "Veli Raporu Taslağı Üret"}
              </button>
            </div>
          )
        }
      >
        <Hata mesaj={islem.hata} />
        {olusan && (
          <p className="basari" style={{ marginBottom: 10 }}>
            Taslak #{olusan} oluşturuldu.{" "}
            <button className="ikincil kucuk" onClick={onayaGit}>Onay Kuyruğunda İncele →</button>
          </p>
        )}
        <p className="ipucu" style={{ marginBottom: 12 }}>
          Yalnız yetkili olduğunuz derslere ait kayıtlar listelenir ve rapora aktarılır.
        </p>

        {secili && (
          <div className="form gozlem">
            <label>
              Ders Gözlemi Ekle
              <textarea
                rows={2}
                value={gozlem}
                onChange={(e) => setGozlem(e.target.value)}
                placeholder="Örn: Grup çalışmasında görev paylaşımına aktif katkı sağladı."
              />
            </label>
            <div className="satir">
              <button
                className="yesil-buton kucuk"
                disabled={gozlem.trim().length < 3 || gozlemIslem.mesgul}
                onClick={() =>
                  gozlemIslem.calistir(async () => {
                    await api.gozlemEkle(secili, dersId, gozlem);
                    setGozlem("");
                    kayitYukle();
                    ogrenciYukle();
                  })
                }
              >
                Gözlemi Kaydet
              </button>
              <small className="ipucu">
                Kişisel veri (ad, telefon, kimlik no veya başka öğrenci kodu) içeren gözlemler kabul edilmez.
              </small>
            </div>
            <Hata mesaj={gozlemIslem.hata} />
          </div>
        )}

        {kayit && (
          <table>
            <thead>
              <tr>
                <th>Tarih</th>
                <th>Ders</th>
                <th>Kayıt Türü</th>
                <th>Değer / Açıklama</th>
              </tr>
            </thead>
            <tbody>
              {kayit.kayitlar.map((k, i) => (
                <tr key={i}>
                  <td>{k.tarih}</td>
                  <td>{k.ders}</td>
                  <td><span className="rozet">{TUR_ETIKET[k.tur] ?? k.tur}</span></td>
                  <td>{degerGoster(k.tur, k.deger)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Bolum>
    </div>
  );
}
