import { Fragment, useState } from "react";
import { api } from "../api/client";
import { Bolum, Hata, useVeri } from "../components/ortak";

const ISLEM_ETIKETI: Record<string, string> = {
  oturum_ac: "Oturum Açma",
  sifre_degistir: "Şifre Değişikliği",
  ders_olustur: "Ders Oluşturma",
  kazanim_toplu_ekle: "Toplu Kazanım İçe Alma",
  belge_yukle: "Materyal Yükleme",
  belge_sil: "Materyal Silme",
  kaynakli_yanit: "Kaynaklı Müfredat Yanıtı",
  soru_taslagi_olustur: "Soru Taslağı Üretimi",
  taslak_soru: "Soru Taslağı Kararı",
  taslak_degerlendirme: "Değerlendirme Taslağı Kararı",
  taslak_rapor: "Veli Raporu Kararı",
  soru_surum: "Soru Sürüm Güncelleme",
  soru_geri_al: "Soru Sürümü Geri Yükleme",
  soru_arsivle: "Soru Arşivleme",
  rubrik_olustur: "Rubrik Oluşturma",
  odev_olustur: "Ödev Oluşturma",
  odev_teslim: "Ödev Teslimi",
  degerlendirme_taslagi: "Değerlendirme Taslağı Üretimi",
  not_kesinlestir: "Not Kesinleştirme",
  ogrenci_ders_kaydi: "Öğrenci Ders Kaydı",
  ogrenci_kaydi_gor: "Öğrenci Kaydı Görüntüleme",
  gozlem_ekle: "Öğretmen Gözlemi",
  rapor_taslagi: "Veli Raporu Taslağı Üretimi",
  erisim: "Yetkisiz Erişim Denemesi",
};

export default function Denetim() {
  const { veri, hata, yukle } = useVeri(() => api.denetim(), []);
  const [sonucFiltre, setSonucFiltre] = useState("tumu");
  const [arama, setArama] = useState("");
  const [acikId, setAcikId] = useState<number | null>(null);

  const liste = (veri ?? []).filter((d) => {
    const sonucOk = sonucFiltre === "tumu" || d.sonuc === sonucFiltre;
    const metin = `${d.islem} ${d.hedef} ${d.rol} ${d.kaynak_surumu}`.toLowerCase();
    const aramaOk = !arama.trim() || metin.includes(arama.trim().toLowerCase());
    return sonucOk && aramaOk;
  });

  return (
    <Bolum
      baslik="Denetim Kaydı"
      sag={
        <div className="satir">
          <input
            placeholder="İşlem veya hedef ara…"
            value={arama}
            onChange={(e) => setArama(e.target.value)}
            style={{ minWidth: 180 }}
          />
          <select value={sonucFiltre} onChange={(e) => setSonucFiltre(e.target.value)}>
            <option value="tumu">Tüm Sonuçlar</option>
            <option value="basarili">Başarılı</option>
            <option value="reddedildi">Engellenen</option>
          </select>
          <button className="ikincil kucuk" onClick={yukle}>Yenile</button>
        </div>
      }
    >
      <Hata mesaj={hata} />
      <table>
        <thead>
          <tr>
            <th>Tarih</th>
            <th>Kullanıcı</th>
            <th>İşlem</th>
            <th>Hedef</th>
            <th>Kaynak Sürümü</th>
            <th>Onay</th>
            <th>Sonuç</th>
          </tr>
        </thead>
        <tbody>
          {liste.map((d) => {
            const ayrintiVar = d.ayrinti && Object.keys(d.ayrinti).length > 0;
            const acik = acikId === d.id;
            return (
              <Fragment key={d.id}>
                <tr
                  className={d.sonuc === "reddedildi" ? "reddedildi" : ""}
                  style={{ cursor: ayrintiVar ? "pointer" : "default" }}
                  onClick={() => ayrintiVar && setAcikId(acik ? null : d.id)}
                >
                  <td>{d.tarih?.replace("T", " ").slice(0, 19)}</td>
                  <td>{d.kullanici_id !== null ? `#${d.kullanici_id}` : "—"} <small>({d.rol})</small></td>
                  <td title={d.islem}>
                    <b>{ISLEM_ETIKETI[d.islem] ?? d.islem}</b>
                    {ayrintiVar && <small style={{ marginLeft: 6 }}>{acik ? "▾" : "▸"}</small>}
                  </td>
                  <td>{d.hedef || "—"}</td>
                  <td>{d.kaynak_surumu || "—"}</td>
                  <td>{d.onay || "—"}</td>
                  <td>
                    <span className={`rozet ${d.sonuc === "reddedildi" ? "rozet-reddedildi" : "rozet-onaylandi"}`}>
                      {d.sonuc === "reddedildi" ? "Engellendi" : "Başarılı"}
                    </span>
                  </td>
                </tr>
                {acik && ayrintiVar && (
                  <tr className="denetim-ayrinti">
                    <td colSpan={7}>
                      <small><b>Denetim Ayrıntısı (#{d.id}):</b> {JSON.stringify(d.ayrinti)}</small>
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
      </table>
      {liste.length === 0 && <p className="ipucu" style={{ marginTop: 10 }}>Filtreye uygun kayıt bulunamadı.</p>}
    </Bolum>
  );
}
