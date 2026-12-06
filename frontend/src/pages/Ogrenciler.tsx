import { useState } from "react";
import { api } from "../api/client";
import { Bolum, Hata, useIslem, useVeri } from "../components/ortak";

export default function Ogrenciler({ dersId, onayaGit }: { dersId: number; onayaGit: () => void }) {
  const { veri: ogrenciler, hata, yukle: ogrenciYukle } = useVeri(() => api.ogrenciler(dersId), [dersId]);
  const [secili, setSecili] = useState<number | null>(null);
  const { veri: kayit, yukle: kayitYukle } = useVeri(() => (secili ? api.kayitlar(secili) : Promise.resolve(null)), [secili]);
  const islem = useIslem();
  const gozlemIslem = useIslem();
  const [olusan, setOlusan] = useState<number | null>(null);
  const [gozlem, setGozlem] = useState("");

  return (
    <div className="iki-sutun genis-sag">
      <Bolum baslik="Öğrenciler">
        <Hata mesaj={hata} />
        <ul className="liste">
          {ogrenciler?.map((o) => (
            <li key={o.id}><button className={o.id === secili ? "aktif" : "ikincil"} onClick={() => { setSecili(o.id); setOlusan(null); }}>
              {o.takma_kimlik} <small>({o.kayit_sayisi} kayıt)</small></button></li>
          ))}
        </ul>
      </Bolum>
      <Bolum baslik={kayit ? `${kayit.takma_kimlik} kayıtları` : "Öğrenci seçin"} sag={secili &&
        <button disabled={islem.mesgul} onClick={() => islem.calistir(async () => setOlusan((await api.raporTaslagi(secili)).id))}>
          Veli raporu taslağı üret</button>}>
        <Hata mesaj={islem.hata} />
        {olusan && <p className="basari">Taslak #{olusan} oluşturuldu. <button className="ikincil" onClick={onayaGit}>Onay kuyruğunda incele →</button></p>}
        <p className="ipucu">Yalnız sizin derslerinize ait kayıtlar gösterilir ve rapora aktarılır. Görüntüleme denetim kaydına yazılır.</p>
        {secili && (
          <div className="form gozlem">
            <label>Gözlem ekle <small>(bu ders için)</small>
              <textarea rows={2} value={gozlem} onChange={(e) => setGozlem(e.target.value)}
                placeholder="ör. Grup çalışmasında sorumluluk aldı." />
            </label>
            <div className="satir">
              <button className="ikincil" disabled={gozlem.trim().length < 3 || gozlemIslem.mesgul}
                onClick={() => gozlemIslem.calistir(async () => {
                  await api.gozlemEkle(secili, dersId, gozlem);
                  setGozlem("");
                  kayitYukle();
                  ogrenciYukle();
                })}>Gözlemi kaydet</button>
              <small className="ipucu">Ad, telefon, kimlik no ve başka öğrencilerin bilgisini yazmayın; kişisel veri içeren gözlem kaydedilmez.</small>
            </div>
            <Hata mesaj={gozlemIslem.hata} />
          </div>
        )}
        {kayit && (
          <table>
            <thead><tr><th>Tarih</th><th>Ders</th><th>Tür</th><th>Değer</th></tr></thead>
            <tbody>{kayit.kayitlar.map((k, i) => (
              <tr key={i}><td>{k.tarih}</td><td>{k.ders}</td><td>{k.tur}</td><td>{k.deger}</td></tr>
            ))}</tbody>
          </table>
        )}
      </Bolum>
    </div>
  );
}
