import { api } from "../api/client";
import { Bolum, Hata, useVeri } from "../components/ortak";

export default function Denetim() {
  const { veri, hata, yukle } = useVeri(() => api.denetim(), []);
  return (
    <Bolum baslik="Denetim kaydı" sag={<button className="ikincil" onClick={yukle}>Yenile</button>}>
      <Hata mesaj={hata} />
      <table>
        <thead><tr><th>Tarih</th><th>Kullanıcı</th><th>İşlem</th><th>Hedef</th><th>Kaynak sürümü</th><th>Onay</th><th>Sonuç</th></tr></thead>
        <tbody>
          {veri?.map((d) => (
            <tr key={d.id} className={d.sonuc === "reddedildi" ? "reddedildi" : ""}>
              <td>{d.tarih?.replace("T", " ").slice(0, 19)}</td>
              <td>{d.kullanici_id !== null ? `#${d.kullanici_id}` : "—"} ({d.rol})</td>
              <td>{d.islem}</td><td>{d.hedef}</td><td>{d.kaynak_surumu}</td><td>{d.onay}</td>
              <td title={JSON.stringify(d.ayrinti)}>{d.sonuc}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Bolum>
  );
}
