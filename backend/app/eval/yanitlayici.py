"""RQ1 için iki koşul: kaynaklı RAG yanıtı ve belgesiz LLM yanıtı.

Bu modül yalnız değerlendirme içindir; ürün içinde soru-cevap ajanı yoktur.
"""
from pydantic import BaseModel

from app.agents.base import Ajan, AjanSonucu, CiktiGecersiz
from app.core.config import settings
from app.core.roles import Yetki
from app.rag.metin import tokenler

SYSTEM_RAG = """Öğretmenin sorusunu YALNIZCA verilen kaynak pasajlara dayanarak kısa (1-2 cümle) yanıtla.
Yanıtı destekleyen pasajın kimliğini (P1, P2, ...) ver. Pasajlarda yanıt yoksa yanitsiz=true yap.
Yalnız şu JSON'u döndür: {"yanit": "...", "kaynak_pasaj": "P1", "yanitsiz": false}"""

SYSTEM_BELGESIZ = """Öğretmenin sorusunu 5. sınıf ders kitabı bilgine göre kısa (1-2 cümle) yanıtla.
Bilginin ders notunda hangi sayfada olduğunu biliyorsan "sayfa" alanına yaz, bilmiyorsan null bırak.
Emin değilsen yanitsiz=true yap.
Yalnız şu JSON'u döndür: {"yanit": "...", "sayfa": null, "yanitsiz": false}"""


class RagYanit(BaseModel):
    yanit: str = ""
    kaynak_pasaj: str | None = None
    yanitsiz: bool = False


class BelgesizYanit(BaseModel):
    yanit: str = ""
    sayfa: int | None = None
    yanitsiz: bool = False


class _Yanitlayici(Ajan):
    ad = "degerlendirme_yanitlayici"
    gerekli_yetki = Yetki.SORU_TASLAGI_OLUSTUR

    def calistir(self, girdi: dict) -> AjanSonucu:  # pragma: no cover - kullanılmaz
        raise NotImplementedError


def rag_yanit(llm, arama_fn, ders_id: int, soru: str) -> dict:
    bulgular = arama_fn(soru, ders_id, settings.rag_k)
    kayit = {"bulgu_sayfalari": [b.sayfa for b in bulgular],
             "en_iyi_kapsam": bulgular[0].kapsam if bulgular else 0.0}
    if not bulgular or bulgular[0].kapsam < settings.rag_min_kapsam:
        return {**kayit, "yanitsiz": True, "yanit": "", "sayfa": None, "pasaj_metni": "",
                "neden": "yetersiz kaynak (model çağrılmadı)"}
    bulgular = [b for b in bulgular if b.skor >= bulgular[0].skor * 0.3]
    pasajlar = {f"P{i}": b for i, b in enumerate(bulgular, start=1)}
    metin = "\n\n".join(f"[{pid}] (s.{b.sayfa})\n{b.metin}" for pid, b in pasajlar.items())
    ajan = _Yanitlayici(llm)
    try:
        c = ajan.json_uret(SYSTEM_RAG, f"SORU: {soru}\n\nKAYNAK PASAJLAR:\n{metin}", RagYanit,
                           {"gorev": "qa", "soru": soru,
                            "pasajlar": [{"id": k, "metin": b.metin} for k, b in pasajlar.items()]})
    except CiktiGecersiz as e:
        return {**kayit, "yanitsiz": True, "yanit": "", "sayfa": None, "pasaj_metni": "", "neden": str(e)}
    b = pasajlar.get((c.kaynak_pasaj or "").strip().upper())
    return {**kayit, "yanitsiz": c.yanitsiz, "yanit": c.yanit,
            "sayfa": b.sayfa if b else None, "pasaj_metni": b.metin if b else "",
            "neden": "" if b or c.yanitsiz else "geçersiz pasaj kimliği"}


def belgesiz_yanit(llm, soru: str, sayfa_metinleri: dict[int, str]) -> dict:
    ajan = _Yanitlayici(llm)
    try:
        c = ajan.json_uret(SYSTEM_BELGESIZ, f"SORU: {soru}", BelgesizYanit, {"gorev": "qa", "soru": soru})
    except CiktiGecersiz as e:
        return {"yanitsiz": True, "yanit": "", "sayfa": None, "pasaj_metni": "", "neden": str(e)}
    return {"yanitsiz": c.yanitsiz, "yanit": c.yanit, "sayfa": c.sayfa,
            "pasaj_metni": sayfa_metinleri.get(c.sayfa, "") if c.sayfa else "", "neden": ""}


def sadakat(yanit: str, kaynak: str) -> float:
    """RAGAS 'faithfulness' benzeri basit gösterge: yanıttaki köklerin kaynakta geçme oranı.

    Manuel doğrulamanın yerine geçmez (rapor §8a); yalnız otomatik ön göstergedir.
    """
    y = set(tokenler(yanit))
    if not y:
        return 0.0
    return len(y & set(tokenler(kaynak))) / len(y)


def dogruluk(yanit: str, anahtarlar: list[str]) -> float:
    """Beklenen anahtar kavramların yanıtta geçme oranı (0-1)."""
    if not anahtarlar:
        return 0.0
    y = set(tokenler(yanit))
    return sum(1 for a in anahtarlar if set(tokenler(a)) <= y) / len(anahtarlar)
