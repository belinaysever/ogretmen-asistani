import { useState } from "react";
import { api, Taslak } from "../api/client";
import { Bolum, DurumRozeti, Hata, Uyarilar, useIslem, useVeri } from "../components/ortak";
import { SoruTaslagiGorunumu } from "./OnayKuyrugu";

export default function SoruUret({ dersId, onayaGit }: { dersId: number; onayaGit: () => void }) {
  const { veri: kazanimlar, yukle } = useVeri(() => api.kazanimlar(dersId), [dersId]);
  const islem = useIslem();
  const topluIslem = useIslem();
  const [form, setForm] = useState({ kazanim_id: 0, zorluk: "orta", soru_turu: "coktan_secmeli", adet: 3, konu: "" });
  const [yeniKazanim, setYeniKazanim] = useState({ kod: "", kazanim_metni: "" });
  const [topluAcik, setTopluAcik] = useState(false);
  const [topluMetin, setTopluMetin] = useState("");
  const [topluBilgi, setTopluBilgi] = useState<string | null>(null);
  const [sonuc, setSonuc] = useState<Taslak | null>(null);
  const kazanimId = form.kazanim_id || kazanimlar?.[0]?.id || 0;

  return (
    <>
      <Bolum baslik="Soru taslağı üret">
        <div className="form">
          <label>Kazanım
            <select value={kazanimId} onChange={(e) => setForm({ ...form, kazanim_id: Number(e.target.value) })}>
              {kazanimlar?.map((k) => <option key={k.id} value={k.id}>{k.kod} — {k.kazanim_metni}</option>)}
            </select>
          </label>
          {kazanimlar?.length === 0 && (
            <p className="uyari-metin">Bu derste kazanım yok. Önce aşağıdan kazanım ekleyin ve ders belgesi yükleyin.</p>
          )}
          <div className="satir">
            <label>Soru türü
              <select value={form.soru_turu} onChange={(e) => setForm({ ...form, soru_turu: e.target.value })}>
                <option value="coktan_secmeli">Çoktan seçmeli</option>
                <option value="dogru_yanlis">Doğru / yanlış</option>
                <option value="acik_uclu">Açık uçlu</option>
              </select>
            </label>
            <label>Zorluk
              <select value={form.zorluk} onChange={(e) => setForm({ ...form, zorluk: e.target.value })}>
                <option value="kolay">Kolay</option><option value="orta">Orta</option><option value="zor">Zor</option>
              </select>
            </label>
            <label>Adet
              <input type="number" min={1} max={10} value={form.adet}
                onChange={(e) => setForm({ ...form, adet: Number(e.target.value) })} />
            </label>
          </div>
          <label>Konu odağı <small>(isteğe bağlı, aramayı daraltır)</small>
            <input value={form.konu} onChange={(e) => setForm({ ...form, konu: e.target.value })} />
          </label>
          <button disabled={!kazanimId || islem.mesgul} onClick={() => islem.calistir(async () =>
            setSonuc(await api.soruTaslagi(dersId, { ...form, kazanim_id: kazanimId })))}>
            {islem.mesgul ? "Üretiliyor…" : "Taslak üret"}
          </button>
          <p className="ipucu">Sorular yalnız yüklenen ders belgelerinden üretilir. Öğretmen onayı olmadan
            soru havuzuna girmez.</p>
        </div>
        <Hata mesaj={islem.hata} />
      </Bolum>

      {sonuc && (
        <Bolum baslik={`Taslak #${sonuc.id}`} sag={<DurumRozeti durum={sonuc.durum} />}>
          <Uyarilar liste={sonuc.uyarilar} />
          {sonuc.durum !== "yetersiz_kaynak" && (
            <>
              <SoruTaslagiGorunumu metin={sonuc.taslak_metni} />
              <button onClick={onayaGit}>Onay kuyruğunda incele →</button>
            </>
          )}
        </Bolum>
      )}

      <Bolum
        baslik={`Kazanım Yönetimi (${kazanimlar?.length ?? 0} kayıtlı)`}
        sag={
          <button className="ikincil kucuk" onClick={() => { setTopluAcik(!topluAcik); setTopluBilgi(null); }}>
            {topluAcik ? "Tekli eklemeye dön" : "Yıllık Plandan Toplu İçe Al"}
          </button>
        }
      >
        {!topluAcik ? (
          <div className="satir">
            <input style={{ maxWidth: 130 }} placeholder="Kod (ör. FEN-5-5)" value={yeniKazanim.kod}
              onChange={(e) => setYeniKazanim({ ...yeniKazanim, kod: e.target.value })} />
            <input placeholder="Kazanım metni" value={yeniKazanim.kazanim_metni}
              onChange={(e) => setYeniKazanim({ ...yeniKazanim, kazanim_metni: e.target.value })} />
            <button className="yesil-buton" disabled={yeniKazanim.kazanim_metni.length < 5 || islem.mesgul}
              onClick={() => islem.calistir(async () => {
                await api.kazanimEkle(dersId, yeniKazanim);
                setYeniKazanim({ kod: "", kazanim_metni: "" });
                yukle();
              })}>Ekle</button>
          </div>
        ) : (
          <div className="form">
            <label>Yıllık plan kazanım satırları <small>(Her satıra bir kazanım: KOD | Kazanım metni)</small>
              <textarea
                rows={4}
                value={topluMetin}
                onChange={(e) => setTopluMetin(e.target.value)}
                placeholder={"FEN-5-5 | Sürtünme kuvvetinin çeşitli ortamlardaki etkilerini açıklar.\nFEN-5-6 | Sürtünme kuvvetini artırma ve azaltmaya yönelik günlük yaşam örnekleri verir."}
              />
            </label>
            <div className="satir">
              <button
                className="yesil-buton"
                disabled={topluMetin.trim().length < 5 || topluIslem.mesgul}
                onClick={() => topluIslem.calistir(async () => {
                  const res = await api.kazanimTopluEkle(dersId, topluMetin);
                  setTopluBilgi(`${res.eklenen_sayisi} yeni kazanım eklendi${res.atlanan_sayisi ? ` (${res.atlanan_sayisi} mükerrer satır atlandı)` : ""}.`);
                  setTopluMetin("");
                  yukle();
                })}
              >
                {topluIslem.mesgul ? "İçe alınıyor…" : "Kazanımları İçe Al"}
              </button>
              {topluBilgi && <span className="basari">{topluBilgi}</span>}
            </div>
            <Hata mesaj={topluIslem.hata} />
          </div>
        )}
      </Bolum>
    </>
  );
}
