// Oturum: POST /oturum/giris ile alınan imzalı anahtar Authorization başlığında gönderilir.
// Rol sunucuda veritabanından okunur; istemcide tutulan bilgi yalnız ekranı düzenlemek içindir.
const ANAHTAR = "oturum";
let token: string | null = (() => {
  try { return sessionStorage.getItem(ANAHTAR); } catch { return null; }
})();
let oturumDustu: () => void = () => {};

export function oturumAyarla(t: string | null) {
  token = t;
  try { t ? sessionStorage.setItem(ANAHTAR, t) : sessionStorage.removeItem(ANAHTAR); } catch { /* yoksay */ }
}
export const oturumVar = () => token !== null;
export function oturumDusunce(fn: () => void) { oturumDustu = fn; }

// Vite geliştirme sunucusunda /api proxy'si, tek port FastAPI demo modunda doğrudan kök kullanılır.
const API_BASE = import.meta.env.DEV ? "/api" : "";

async function istek<T>(yol: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
  if (init.body && !(init.body instanceof FormData)) headers["Content-Type"] = "application/json";
  const r = await fetch(`${API_BASE}${yol}`, { ...init, headers });
  if (r.status === 401 && token && !yol.startsWith("/oturum/")) {
    oturumAyarla(null);
    oturumDustu();
  }
  if (!r.ok) {
    if (r.status === 500 && !(r.headers.get("content-type") ?? "").includes("json")) {
      // Geliştirme sunucusu (vite) backend'e ulaşamayınca gövdesiz 500 döner
      throw new Error("Sunucuya ulaşılamadı — backend terminalinin çalıştığını kontrol edin.");
    }
    let mesaj = r.statusText;
    try {
      const j = await r.json();
      mesaj = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch { /* gövde yok */ }
    throw new Error(`${r.status} · ${mesaj}`);
  }
  return r.status === 204 ? (undefined as T) : r.json();
}

const get = <T,>(y: string) => istek<T>(y);
const post = <T,>(y: string, b?: unknown) =>
  istek<T>(y, { method: "POST", body: b instanceof FormData ? b : b === undefined ? undefined : JSON.stringify(b) });
const patch = <T,>(y: string, b: unknown) => istek<T>(y, { method: "PATCH", body: JSON.stringify(b) });
const del = (y: string) => istek<void>(y, { method: "DELETE" });

// ---- Tipler ----
export type Kullanici = { id: number; ad: string; rol: "ogretmen" | "ogrenci" | "yonetici"; kullanici_adi: string };
export type Ders = { id: number; ad: string; sinif: number };
export type Kazanim = { id: number; kod: string; kazanim_metni: string };
export type Belge = {
  id: number; dosya_adi: string; surum: number; aktif: boolean; sayfa_sayisi: number;
  metin_yok_sayfalar: number[]; kaynak_haklari: string; olusturma: string;
};
export type Kaynak = { pasaj_id: number; belge_id: number; dosya_adi: string; sayfa: number; surum: number };
export type Bulgu = Kaynak & { metin: string; skor: number; kapsam: number };
export type UretilenSoru = {
  soru: string; secenekler: string[]; cevap_anahtari: string; kazanim_etiketi: string;
  kaynak_alinti: string; kaynak: Kaynak; uyarilar: string[];
};
export type OlcutDeg = {
  id: number; olcut: string; agirlik: number; max_puan: number; aciklama: string;
  kanit: string; puan_onerisi: number | null; gerekce: string; belirsiz: boolean;
};
export type Taslak = {
  id: number; gorev: "soru" | "degerlendirme" | "rapor"; ders_id: number | null;
  hedef_tur: string; hedef_id: number | null;
  taslak_metni: any; kaynaklar: Kaynak[]; uyarilar: string[]; belirsiz: boolean;
  durum: string; olusturan_ajan: string; model: string; duzenleme_sayisi: number; olusturma: string;
};
export type Soru = {
  id: number; soru_turu: string; zorluk: string; metin: string; secenekler: string[];
  cevap: string; kaynak: Kaynak; kazanim_id: number | null;
  kok_id: number | null; surum: number; onceki_id: number | null; aktif: boolean;
  degisiklik_notu: string; olusturma: string;
};
export type Rubrik = { id: number; ad: string; olcutler: { id: number; olcut: string; agirlik: number; max_puan: number; aciklama: string }[] };
export type Odev = {
  id: number; baslik: string; aciklama: string; rubrik_id: number; kazanim_id: number | null;
  son_teslim_tarihi?: string | null;
};
export type TeslimSatiri = {
  id: number; ogrenci: string; yanit: string; tarih: string;
  taslak: {
    id: number; durum: string; toplam_oneri: number; belirsiz?: boolean;
    olcut_puanlari?: { id: number; olcut: string; puan: number | null; max_puan: number }[];
  } | null;
  not: { puan: number } | null;
};
export type OgrenciSatiri = { id: number; takma_kimlik: string; kayit_sayisi: number };
export type Kayit = { tarih: string; ders: string; tur: string; deger: string };
export type DenetimSatiri = {
  id: number; islem: string; kullanici_id: number | null; rol: string; hedef: string;
  kaynak_surumu: string; onay: string; sonuc: string; tarih: string; ayrinti: Record<string, unknown>;
};
export type OgrenciOdevi = {
  odev: { id: number; baslik: string; aciklama: string; ders_ad?: string; son_teslim_tarihi?: string | null };
  teslim: { id: number; yanit: string } | null;
  not: number | null;
  geri_bildirim: { genel: string; olcutler: { olcut: string; gerekce: string }[] } | null;
};

export type Saglik = { durum: string; llm: string; model?: string; yedek_aktif?: boolean; arama: string };
export type Ozet = {
  ders_sayisi: number; belge_sayisi: number; aktif_soru_sayisi: number; ogrenci_sayisi: number;
  odev_sayisi: number; teslim_sayisi: number; kesin_not_sayisi: number; bekleyen_taslak: number;
  bekleyen_dagilim: { soru: number; degerlendirme: number; rapor: number };
};

export const api = {
  saglik: () => get<Saglik>("/health"),
  ozet: () => get<Ozet>("/ozet"),
  giris: (kullanici_adi: string, sifre: string) =>
    post<{ token: string; kullanici: Kullanici }>("/oturum/giris", { kullanici_adi, sifre }),
  demoHesaplar: () => get<{ kullanici_adi: string; ad: string; rol: string }[]>("/oturum/demo-hesaplar"),
  ben: () => get<Kullanici>("/ben"),
  dersler: () => get<Ders[]>("/dersler"),
  kazanimlar: (d: number) => get<Kazanim[]>(`/dersler/${d}/kazanimlar`),
  kazanimEkle: (d: number, b: { kod: string; kazanim_metni: string }) => post<Kazanim>(`/dersler/${d}/kazanimlar`, b),
  belgeler: (d: number) => get<Belge[]>(`/dersler/${d}/belgeler`),
  belgeYukle: (d: number, f: FormData) => post<Belge>(`/dersler/${d}/belgeler`, f),
  belgeSil: (id: number) => del(`/belgeler/${id}`),
  ara: (d: number, q: string) => get<{ yeterli: boolean; bulgular: Bulgu[] }>(`/dersler/${d}/ara?q=${encodeURIComponent(q)}`),
  soruTaslagi: (d: number, b: object) => post<Taslak>(`/dersler/${d}/soru-taslagi`, b),
  sorular: (d: number, arsiv = false) => get<Soru[]>(`/dersler/${d}/sorular${arsiv ? "?arsiv=true" : ""}`),
  soruDuzenle: (id: number, b: { metin: string; secenekler: string[]; cevap: string; degisiklik_notu: string }) =>
    istek<Soru>(`/sorular/${id}`, { method: "PUT", body: JSON.stringify(b) }),
  soruArsivle: (id: number) => del(`/sorular/${id}`),
  soruSurumleri: (id: number) => get<Soru[]>(`/sorular/${id}/surumler`),
  gozlemEkle: (o: number, ders_id: number, metin: string) => post(`/ogrenciler/${o}/gozlem`, { ders_id, metin }),
  taslaklar: (q = "") => get<Taslak[]>(`/taslaklar${q}`),
  taslakKarar: (id: number, b: { durum: string; taslak_metni?: object; aciklama?: string }) => patch<Taslak>(`/taslaklar/${id}`, b),
  rubrikler: (d: number) => get<Rubrik[]>(`/dersler/${d}/rubrikler`),
  rubrikOlustur: (d: number, b: object) => post<Rubrik>(`/dersler/${d}/rubrikler`, b),
  odevler: (d: number) => get<Odev[]>(`/dersler/${d}/odevler`),
  odevOlustur: (d: number, b: object) => post<Odev>(`/dersler/${d}/odevler`, b),
  teslimler: (o: number) => get<TeslimSatiri[]>(`/odevler/${o}/teslimler`),
  degerlendir: (t: number) => post<Taslak>(`/teslimler/${t}/degerlendirme-taslagi`),
  kesinlestir: (t: number, b: object) => post(`/teslimler/${t}/kesinlestir`, b),
  ogrenciler: (d: number) => get<OgrenciSatiri[]>(`/dersler/${d}/ogrenciler`),
  kayitlar: (o: number) => get<{ takma_kimlik: string; kayitlar: Kayit[] }>(`/ogrenciler/${o}/kayitlar`),
  raporTaslagi: (o: number) => post<Taslak>(`/ogrenciler/${o}/rapor-taslagi`),
  denetim: () => get<DenetimSatiri[]>("/denetim?limit=200"),
  benimOdevlerim: () => get<OgrenciOdevi[]>("/ben/odevler"),
  teslimEt: (o: number, yanit: string) => post(`/odevler/${o}/teslim`, { yanit }),
};
