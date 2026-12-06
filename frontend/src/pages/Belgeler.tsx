import { FormEvent, useRef, useState } from "react";
import { api, Bulgu } from "../api/client";
import { Bolum, Hata, KaynakEtiketi, useIslem, useVeri } from "../components/ortak";

export default function Belgeler({ dersId }: { dersId: number }) {
  const { veri: belgeler, hata, yukle } = useVeri(() => api.belgeler(dersId), [dersId]);
  const islem = useIslem();
  const [dosya, setDosya] = useState<File | null>(null);
  const dosyaRef = useRef<HTMLInputElement>(null);
  const [haklar, setHaklar] = useState("");
  const [sorgu, setSorgu] = useState("");
  const [sonuc, setSonuc] = useState<{ yeterli: boolean; bulgular: Bulgu[] } | null>(null);

  const gonder = (e: FormEvent) => {
    e.preventDefault();
    if (!dosya) return;
    const f = new FormData();
    f.append("dosya", dosya);
    f.append("kaynak_haklari", haklar);
    islem.calistir(async () => {
      await api.belgeYukle(dersId, f);
      setDosya(null);
      if (dosyaRef.current) dosyaRef.current.value = "";
      yukle();
    });
  };

  return (
    <>
      <Bolum baslik="Ders belgesi yükle">
        <form className="form" onSubmit={gonder}>
          <label>PDF dosyası
            <input ref={dosyaRef} type="file" accept="application/pdf" onChange={(e) => setDosya(e.target.files?.[0] ?? null)} />
          </label>
          <label>Kaynak / kullanım hakkı <small>(zorunlu: telif ve izin kontrolü)</small>
            <input value={haklar} onChange={(e) => setHaklar(e.target.value)}
              placeholder="ör. Öğretmenin kendi ders notu" />
          </label>
          <button disabled={!dosya || !haklar.trim() || islem.mesgul}>
            {islem.mesgul ? "Yükleniyor…" : "Yükle ve indeksle"}
          </button>
          <p className="ipucu">Aynı adla yeni dosya yüklerseniz sürüm artar; eski sürüm aramadan çıkar ama
            eski atıflar korunur. Aynı içerik ikinci kez yüklenemez.</p>
        </form>
        <Hata mesaj={islem.hata} />
      </Bolum>

      <Bolum baslik="Belgeler">
        <Hata mesaj={hata} />
        <table>
          <thead><tr><th>Dosya</th><th>Sürüm</th><th>Sayfa</th><th>Kaynak hakkı</th><th>Durum</th><th /></tr></thead>
          <tbody>
            {belgeler?.map((b) => (
              <tr key={b.id} className={b.aktif ? "" : "soluk"}>
                <td>{b.dosya_adi}</td>
                <td>v{b.surum}</td>
                <td>{b.sayfa_sayisi}{b.metin_yok_sayfalar.length > 0 &&
                  <span className="uyari-metin" title="Metin çıkarılamadı; OCR gerekebilir">
                    {" "}⚠ metinsiz: {b.metin_yok_sayfalar.join(", ")}</span>}</td>
                <td>{b.kaynak_haklari}</td>
                <td>{b.aktif ? "Aktif" : "Eski sürüm"}</td>
                <td><button className="ikincil" onClick={() => {
                  if (confirm(`${b.dosya_adi} v${b.surum} ve tüm pasajları silinsin mi?`))
                    islem.calistir(async () => { await api.belgeSil(b.id); yukle(); });
                }}>Sil</button></td>
              </tr>
            ))}
          </tbody>
        </table>
        {belgeler?.length === 0 && <p>Henüz belge yok.</p>}
      </Bolum>

      <Bolum baslik="RAG aramasını dene">
        <form className="satir" onSubmit={(e) => {
          e.preventDefault();
          islem.calistir(async () => setSonuc(await api.ara(dersId, sorgu)));
        }}>
          <input value={sorgu} onChange={(e) => setSorgu(e.target.value)} placeholder="ör. hücre duvarı kloroplast" />
          <button disabled={!sorgu.trim()}>Ara</button>
        </form>
        {sonuc && (
          <>
            <p className={sonuc.yeterli ? "basari" : "uyari-metin"}>
              {sonuc.yeterli ? "Yeterli kaynak bulundu." : "Yetersiz kaynak: ajan bu sorgu için soru üretmez."}
            </p>
            {sonuc.bulgular.map((b) => (
              <div key={b.pasaj_id} className="kart">
                <KaynakEtiketi k={b} /> <small>skor {b.skor} · kapsam {Math.round(b.kapsam * 100)}%</small>
                <p>{b.metin}</p>
              </div>
            ))}
          </>
        )}
      </Bolum>
    </>
  );
}
