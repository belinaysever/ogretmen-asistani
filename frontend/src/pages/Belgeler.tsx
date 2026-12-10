import { FormEvent, useRef, useState } from "react";
import { api, Bulgu, KaynakliYanitSonucu } from "../api/client";
import { Bolum, Hata, KaynakEtiketi, MATERYAL_TURU_ETIKETI, Uyarilar, useIslem, useVeri } from "../components/ortak";

export default function Belgeler({ dersId }: { dersId: number }) {
  const { veri: belgeler, hata, yukle } = useVeri(() => api.belgeler(dersId), [dersId]);
  const islem = useIslem();
  const yanitIslem = useIslem();
  const [dosya, setDosya] = useState<File | null>(null);
  const dosyaRef = useRef<HTMLInputElement>(null);
  const [haklar, setHaklar] = useState("");
  const [materyalTuru, setMateryalTuru] = useState("ders_notu");
  const [sorgu, setSorgu] = useState("");
  const [sonuc, setSonuc] = useState<{ yeterli: boolean; bulgular: Bulgu[] } | null>(null);
  const [mufredatSorusu, setMufredatSorusu] = useState("");
  const [kaynakliSonuc, setKaynakliSonuc] = useState<KaynakliYanitSonucu | null>(null);

  const gonder = (e: FormEvent) => {
    e.preventDefault();
    if (!dosya) return;
    const f = new FormData();
    f.append("dosya", dosya);
    f.append("kaynak_haklari", haklar);
    f.append("materyal_turu", materyalTuru);
    islem.calistir(async () => {
      await api.belgeYukle(dersId, f);
      setDosya(null);
      if (dosyaRef.current) dosyaRef.current.value = "";
      yukle();
    });
  };

  return (
    <>
      <Bolum baslik="Ders Materyali Yükle (PDF, Yıllık Plan, Ders Kitabı)">
        <form className="form" onSubmit={gonder}>
          <div className="satir">
            <label style={{ flex: 2 }}>Materyal dosyası <small>(PDF, DOCX veya TXT/MD)</small>
              <input ref={dosyaRef} type="file" accept=".pdf,.docx,.txt,.md,application/pdf"
                onChange={(e) => setDosya(e.target.files?.[0] ?? null)} />
            </label>
            <label style={{ flex: 1 }}>Materyal türü
              <select value={materyalTuru} onChange={(e) => setMateryalTuru(e.target.value)}>
                <option value="ders_notu">Ders Notu</option>
                <option value="ders_kitabi">Ders Kitabı</option>
                <option value="yillik_plan">Yıllık Plan</option>
              </select>
            </label>
          </div>
          <label>Kaynak / kullanım hakkı <small>(zorunlu: telif ve izin kontrolü)</small>
            <input value={haklar} onChange={(e) => setHaklar(e.target.value)}
              placeholder="ör. Öğretmenin kendi ders notu / MEB açık erişim yıllık planı" />
          </label>
          <button disabled={!dosya || !haklar.trim() || islem.mesgul}>
            {islem.mesgul ? "Yükleniyor…" : "Yükle ve indeksle"}
          </button>
          <p className="ipucu">Aynı adla yeni dosya yüklerseniz sürüm artar; eski sürüm aramadan çıkar ama
            eski atıflar korunur. Aynı içerik ikinci kez yüklenemez.</p>
        </form>
        <Hata mesaj={islem.hata} />
      </Bolum>

      <Bolum baslik="Yüklü Ders Materyalleri">
        <Hata mesaj={hata} />
        <table>
          <thead><tr><th>Dosya</th><th>Tür</th><th>Sürüm</th><th>Sayfa / Bölüm</th><th>Kaynak hakkı</th><th>Durum</th><th /></tr></thead>
          <tbody>
            {belgeler?.map((b) => (
              <tr key={b.id} className={b.aktif ? "" : "soluk"}>
                <td>{b.dosya_adi}</td>
                <td><span className="rozet">{MATERYAL_TURU_ETIKETI[b.materyal_turu ?? "ders_notu"] ?? b.materyal_turu}</span></td>
                <td>v{b.surum}</td>
                <td>{b.sayfa_sayisi}{b.metin_yok_sayfalar.length > 0 &&
                  <span className="uyari-metin" title="Metin çıkarılamadı; OCR gerekebilir">
                    {" "}⚠ metinsiz: {b.metin_yok_sayfalar.join(", ")}</span>}</td>
                <td>{b.kaynak_haklari}</td>
                <td>{b.aktif ? "Aktif" : "Eski sürüm"}</td>
                <td><button className="ikincil kucuk" onClick={() => {
                  if (confirm(`${b.dosya_adi} v${b.surum} ve tüm pasajları silinsin mi?`))
                    islem.calistir(async () => { await api.belgeSil(b.id); yukle(); });
                }}>Sil</button></td>
              </tr>
            ))}
          </tbody>
        </table>
        {belgeler?.length === 0 && <p>Henüz materyal yüklenmemiş.</p>}
      </Bolum>

      <Bolum baslik="Kaynaklı Yanıt ve Atıf Mekanizması (Müfredat Soru-Cevap)">
        <p className="ipucu" style={{ marginTop: 0, marginBottom: 10 }}>
          Sorular yalnızca bu dersin aktif materyallerinden yanıtlanır; kapsam dışı sorularda model çağrılmaz ve ek kaynak istenir.
        </p>
        <form className="satir" onSubmit={(e) => {
          e.preventDefault();
          yanitIslem.calistir(async () => setKaynakliSonuc(await api.kaynakliYanit(dersId, mufredatSorusu)));
        }}>
          <input value={mufredatSorusu} onChange={(e) => setMufredatSorusu(e.target.value)}
            placeholder="ör. Sürtünme kuvveti pürüzlü yüzeylerde nasıl değişir? / Fotosentez hangi organelde gerçekleşir?" />
          <button disabled={mufredatSorusu.trim().length < 4 || yanitIslem.mesgul}>
            {yanitIslem.mesgul ? "Kaynaklar taranıyor…" : "Kaynaklı Yanıtla"}
          </button>
        </form>
        <Hata mesaj={yanitIslem.hata} />
        {kaynakliSonuc && (
          <div className={`kaynakli-yanit-karti ${kaynakliSonuc.yanitsiz ? "yanitsiz" : ""}`}>
            {kaynakliSonuc.yanitsiz ? (
              <>
                <b>Yanıtsız Kalındı (Kapsam Dışı / Yetersiz Kaynak)</b>
                <p style={{ margin: "6px 0" }}>{kaynakliSonuc.ek_kaynak_onerisi}</p>
                <Uyarilar liste={kaynakliSonuc.uyarilar} />
              </>
            ) : (
              <>
                <div className="satir" style={{ justifyContent: "space-between", marginBottom: 6 }}>
                  {kaynakliSonuc.kaynak && <KaynakEtiketi k={kaynakliSonuc.kaynak} />}
                  <small>
                    Otomatik sadakat ön göstergesi:{" "}
                    <b>%{Math.round((kaynakliSonuc.sadakat_gostergesi ?? 0) * 100)}</b>{" "}
                    · kapsam %{Math.round(kaynakliSonuc.en_iyi_kapsam * 100)}
                  </small>
                </div>
                <p style={{ margin: "8px 0" }}><b>Yanıt:</b> {kaynakliSonuc.yanit}</p>
                {kaynakliSonuc.dogrudan_alinti && (
                  <blockquote style={{ margin: "8px 0" }}>
                    <small>Doğrudan kaynak alıntısı:</small><br />
                    “{kaynakliSonuc.dogrudan_alinti}”
                  </blockquote>
                )}
                <Uyarilar liste={kaynakliSonuc.uyarilar} />
              </>
            )}
          </div>
        )}
      </Bolum>

      <Bolum baslik="Kaynak Pasaj Arama ve Kapsam Doğrulama">
        <form className="satir" onSubmit={(e) => {
          e.preventDefault();
          islem.calistir(async () => setSonuc(await api.ara(dersId, sorgu)));
        }}>
          <input value={sorgu} onChange={(e) => setSorgu(e.target.value)} placeholder="ör. hücre duvarı kloroplast" />
          <button className="ikincil" disabled={!sorgu.trim()}>Pasaj Ara</button>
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
