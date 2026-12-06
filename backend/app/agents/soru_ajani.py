"""Soru Oluşturma Ajanı (rapor §5a).

Girdi: ders, kazanım, sınıf, zorluk, soru türü. Araç: RAG araması.
Çıktı: soru, cevap anahtarı, kazanım etiketi, kaynak (belge/sürüm/sayfa), güven uyarısı.
Öğretmen onaylamadan soru havuzuna yayımlanmaz.
"""
from collections.abc import Callable

from pydantic import BaseModel, Field

from app.agents.base import Ajan, AjanSonucu, YetersizKaynak
from app.core.config import settings
from app.core.roles import Yetki
from app.rag.metin import icerir_mi, normalize
from app.rag.store import Bulgu

SORU_TURLERI = {"coktan_secmeli", "dogru_yanlis", "acik_uclu"}
ZORLUKLAR = {"kolay", "orta", "zor"}

SYSTEM = """Sen bir öğretmen asistanısın ve yalnızca SORU TASLAĞI hazırlarsın.
Kurallar:
- Soruyu YALNIZCA verilen kaynak pasajlara dayandır; pasajlarda olmayan bilgi ekleme.
- Her soru için tek bir kaynak pasaj kimliği (P1, P2, ...) ver ve cevabı destekleyen cümleyi
  pasajdan AYNEN "kaynak_alinti" alanına kopyala.
- Sınıf düzeyine ve istenen zorluğa uygun, Türkçe ve açık ifadeler kullan.
- Çoktan seçmeli sorularda 4 seçenek ver; doğru cevap seçeneklerden biri olmalı.
- Emin olmadığın noktayı "guven_uyarisi" alanında belirt.
Yalnız şu JSON'u döndür:
{"sorular": [{"soru": "...", "secenekler": ["..."], "cevap_anahtari": "...",
  "kazanim_etiketi": "...", "kaynak_pasaj": "P1", "kaynak_alinti": "...", "guven_uyarisi": "..."}]}"""


class UretilenSoru(BaseModel):
    soru: str = Field(min_length=5)
    secenekler: list[str] = []
    cevap_anahtari: str = Field(min_length=1)
    kazanim_etiketi: str = ""
    kaynak_pasaj: str
    kaynak_alinti: str = ""
    guven_uyarisi: str = ""


class SoruCiktisi(BaseModel):
    sorular: list[UretilenSoru]


AramaFn = Callable[[str, int, int], list[Bulgu]]


class SoruAjani(Ajan):
    ad = "soru_olusturma"
    gerekli_yetki = Yetki.SORU_TASLAGI_OLUSTUR

    def __init__(self, llm, arama_fn: AramaFn):
        super().__init__(llm)
        self.arama_fn = arama_fn

    def calistir(self, girdi: dict) -> AjanSonucu:
        # girdi: ders_id, kazanim_kodu, kazanim_metni, sinif, zorluk, soru_turu, adet, konu?
        sorgu = f"{girdi['kazanim_metni']} {girdi.get('konu') or ''}"
        bulgular = self.arama_fn(sorgu, girdi["ders_id"], settings.rag_k)
        if not bulgular or bulgular[0].kapsam < settings.rag_min_kapsam:
            raise YetersizKaynak(
                "Kazanımla eşleşen kaynak pasaj bulunamadı. İlgili ders belgesini yükleyin "
                "veya kazanım/konu ifadesini değiştirin."
            )
        # En iyi eşleşmenin %30'undan zayıf pasajlar modele verilmez (alakasız bağlam = uydurma riski)
        bulgular = [b for b in bulgular if b.skor >= bulgular[0].skor * 0.3]
        pasajlar = {f"P{i}": b for i, b in enumerate(bulgular, start=1)}
        baglam_metni = "\n\n".join(
            f"[{pid}] ({b.dosya_adi}, s.{b.sayfa})\n{b.metin}" for pid, b in pasajlar.items()
        )
        prompt = (
            f"Kazanım ({girdi['kazanim_kodu']}): {girdi['kazanim_metni']}\n"
            f"Sınıf: {girdi['sinif']}\nZorluk: {girdi['zorluk']}\n"
            f"Soru türü: {girdi['soru_turu']}\nSoru sayısı: {girdi['adet']}\n\n"
            f"KAYNAK PASAJLAR:\n{baglam_metni}"
        )
        baglam = {
            "gorev": "soru", "adet": girdi["adet"], "soru_turu": girdi["soru_turu"],
            "kazanim_kodu": girdi["kazanim_kodu"],
            "pasajlar": [{"id": pid, "metin": b.metin} for pid, b in pasajlar.items()],
        }
        cikti = self.json_uret(SYSTEM, prompt, SoruCiktisi, baglam)

        gecerli, uyarilar = [], []
        for i, s in enumerate(cikti.sorular, start=1):
            bulgu = pasajlar.get(s.kaynak_pasaj.strip().upper())
            if bulgu is None:
                uyarilar.append(f"Soru {i} atlandı: geçersiz kaynak pasaj '{s.kaynak_pasaj}'.")
                continue
            if girdi["soru_turu"] == "coktan_secmeli":
                if len(s.secenekler) < 2 or normalize(s.cevap_anahtari) not in map(normalize, s.secenekler):
                    uyarilar.append(f"Soru {i} atlandı: cevap anahtarı seçenekler arasında değil.")
                    continue
            soru_uyarilari = [s.guven_uyarisi] if s.guven_uyarisi else []
            if not s.kaynak_alinti or not icerir_mi(bulgu.metin, s.kaynak_alinti):
                soru_uyarilari.append("Alıntı kaynak pasajda birebir bulunamadı; kaynağı kontrol edin.")
            gecerli.append({
                "id": f"Q{len(gecerli) + 1}",
                **s.model_dump(exclude={"kaynak_pasaj", "guven_uyarisi"}),
                "kaynak": bulgu.kaynak(),
                "uyarilar": soru_uyarilari,
            })

        if not gecerli:
            raise YetersizKaynak("Model kaynağa bağlanabilen geçerli soru üretemedi. " + " ".join(uyarilar))
        if len(gecerli) < girdi["adet"]:
            uyarilar.append(f"{girdi['adet']} soru istendi, {len(gecerli)} geçerli soru üretildi.")

        return AjanSonucu(
            taslak={
                "sorular": gecerli,
                "kazanim_id": girdi.get("kazanim_id"),
                "kazanim_kodu": girdi["kazanim_kodu"],
                "soru_turu": girdi["soru_turu"],
                "zorluk": girdi["zorluk"],
                "sinif": girdi["sinif"],
            },
            kaynaklar=[b.kaynak() for b in bulgular],
            uyarilar=uyarilar,
            belirsiz=any(q["uyarilar"] for q in gecerli),
        )
