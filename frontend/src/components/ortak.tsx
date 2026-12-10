import { ReactNode, useCallback, useEffect, useState } from "react";
import { Kaynak } from "../api/client";

export const DURUM_ETIKETI: Record<string, string> = {
  ogretmen_onayi_bekliyor: "Onay bekliyor",
  duzenlendi: "Düzenlendi",
  onaylandi: "Onaylandı",
  reddedildi: "Reddedildi",
  yetersiz_kaynak: "Yetersiz kaynak",
};

export const GOREV_ETIKETI: Record<string, string> = {
  soru: "Soru Taslağı",
  degerlendirme: "Değerlendirme Taslağı",
  rapor: "Veli Raporu Taslağı",
};

export const AJAN_ETIKETI: Record<string, string> = {
  soru_olusturma: "Soru Oluşturma Ajanı",
  odev_degerlendirme: "Ödev Değerlendirme Ajanı",
  analiz_rapor: "Analiz & Rapor Ajanı",
};

export const SORU_TURU_ETIKETI: Record<string, string> = {
  coktan_secmeli: "Çoktan Seçmeli",
  dogru_yanlis: "Doğru / Yanlış",
  acik_uclu: "Açık Uçlu",
};

export const ZORLUK_ETIKETI: Record<string, string> = {
  kolay: "Kolay",
  orta: "Orta",
  zor: "Zor",
};

export const MATERYAL_TURU_ETIKETI: Record<string, string> = {
  ders_notu: "Ders Notu",
  ders_kitabi: "Ders Kitabı",
  yillik_plan: "Yıllık Plan",
};

export function DurumRozeti({ durum }: { durum: string }) {
  return <span className={`rozet rozet-${durum}`}>{DURUM_ETIKETI[durum] ?? durum}</span>;
}

export function KaynakEtiketi({ k }: { k: Kaynak }) {
  return (
    <span className="kaynak" title={`pasaj #${k.pasaj_id}`}>
      📄 {k.dosya_adi} · s.{k.sayfa} · v{k.surum}
    </span>
  );
}

export function Uyarilar({ liste }: { liste: string[] }) {
  if (!liste?.length) return null;
  return (
    <ul className="uyarilar">
      {liste.map((u, i) => <li key={i}>⚠ {u}</li>)}
    </ul>
  );
}

export function Hata({ mesaj }: { mesaj: string | null }) {
  return mesaj ? <p className="hata">{mesaj}</p> : null;
}

export function Bolum({ baslik, children, sag }: { baslik: string; children: ReactNode; sag?: ReactNode }) {
  return (
    <section className="bolum">
      <div className="bolum-baslik"><h2>{baslik}</h2>{sag}</div>
      {children}
    </section>
  );
}

/** Basit veri yükleme kancası: yukle() ile yeniler, hataları metin olarak döndürür. */
export function useVeri<T>(fn: () => Promise<T>, bagimliliklar: unknown[]) {
  const [veri, setVeri] = useState<T | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const yukle = useCallback(() => {
    setHata(null);
    fn().then(setVeri).catch((e) => setHata(String(e.message ?? e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, bagimliliklar);
  useEffect(() => { yukle(); }, [yukle]);
  return { veri, hata, yukle, setHata };
}

/** Async işlemi çalıştırır; meşgul durumunu ve hatayı yönetir. */
export function useIslem() {
  const [mesgul, setMesgul] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const calistir = async (fn: () => Promise<unknown>) => {
    setMesgul(true);
    setHata(null);
    try { await fn(); } catch (e: any) { setHata(String(e.message ?? e)); } finally { setMesgul(false); }
  };
  return { mesgul, hata, calistir };
}
