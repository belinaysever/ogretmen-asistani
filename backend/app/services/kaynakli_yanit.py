"""Kaynaklı yanıt ve atıf mekanizması (rapor §4, §8a, §9 madde 3, §10 çıktı 4).

Öğretmenin müfredat sorusunu YALNIZCA yüklü aktif ders materyallerine dayanarak yanıtlar;
belge + sürüm + sayfa + doğrudan alıntı ve otomatik sadakat ön göstergesi döndürür.
Kapsam yetersizse LLM çağrılmaz, yanıtsız kalınır ve ek kaynak yükleme uyarısı üretilir.
"""
from pydantic import BaseModel

from app.agents.base import Ajan, AjanSonucu, CiktiGecersiz
from app.core.config import settings
from app.core.roles import Yetki
from app.eval.yanitlayici import sadakat
from app.rag.metin import cumleler, icerir_mi, tokenler

SYSTEM_KAYNAKLI_YANIT = """Sen bir öğretmen asistanısın. Öğretmenin müfredat sorusunu YALNIZCA verilen kaynak pasajlara dayanarak 1-3 cümleyle yanıtla.
Kurallar:
- Pasajlarda açıkça yer almayan hiçbir dış bilgiyi ekleme; pasajlar soruyu yanıtlamıyorsa "yanitsiz": true döndür.
- Yanıtı dayandırdığın pasajın kimliğini ("P1", "P2", ...) "kaynak_pasaj" alanına yaz.
- "dogrudan_alinti" alanına seçtiğin pasajdan ilgili cümleyi AYNEN kopyala.
Yalnız şu JSON'u döndür:
{"yanit": "...", "kaynak_pasaj": "P1", "dogrudan_alinti": "...", "yanitsiz": false}"""


class _KaynakliYanitModeli(BaseModel):
    yanit: str = ""
    kaynak_pasaj: str | None = None
    dogrudan_alinti: str = ""
    yanitsiz: bool = False


class _KaynakliYanitAjani(Ajan):
    ad = "kaynakli_yanit"
    gerekli_yetki = Yetki.SORU_TASLAGI_OLUSTUR

    def calistir(self, girdi: dict) -> AjanSonucu:  # pragma: no cover
        raise NotImplementedError


def _en_yakin_cumle(soru: str, pasaj_metni: str) -> str:
    soru_tok = set(tokenler(soru))
    adaylar = cumleler(pasaj_metni) or [pasaj_metni]
    return max(adaylar, key=lambda c: len(soru_tok & set(tokenler(c))))


def kaynakli_yanit_uret(llm, arama_fn, ders_id: int, soru: str) -> dict:
    """Aktif ders materyallerinden kaynaklı ve sayfa atıflı yanıt üretir."""
    bulgular = arama_fn(soru, ders_id, settings.rag_k)
    en_iyi_kapsam = round(bulgular[0].kapsam, 3) if bulgular else 0.0

    if not bulgular or en_iyi_kapsam < settings.rag_min_kapsam:
        return {
            "soru": soru,
            "yanitsiz": True,
            "yanit": "",
            "kaynak": None,
            "dogrudan_alinti": "",
            "sadakat_gostergesi": None,
            "en_iyi_kapsam": en_iyi_kapsam,
            "llm_cagri": 0,
            "model": llm.name,
            "ek_kaynak_onerisi": (
                "Yüklü ders materyallerinde bu soruyu yanıtlayacak yeterli kapsam bulunamadı. "
                "Lütfen ilgili konuya ait ders notunu, yıllık planı veya ders kitabı sayfalarını yükleyin."
            ),
            "uyarilar": [
                "Kapsam dışı veya yetersiz kaynak tespit edildi; uydurma yanıt üretmemek için model çağrılmadı."
            ],
            "aday_pasajlar": [b.__dict__ for b in bulgular[:3]],
        }

    secilenler = [b for b in bulgular if b.skor >= bulgular[0].skor * 0.3]
    pasajlar = {f"P{i}": b for i, b in enumerate(secilenler, start=1)}
    metin = "\n\n".join(
        f"[{pid}] ({b.dosya_adi} · s.{b.sayfa} · v{b.surum})\n{b.metin}"
        for pid, b in pasajlar.items()
    )

    ajan = _KaynakliYanitAjani(llm)
    try:
        cikti = ajan.json_uret(
            SYSTEM_KAYNAKLI_YANIT,
            f"SORU: {soru}\n\nKAYNAK PASAJLAR:\n{metin}",
            _KaynakliYanitModeli,
            {
                "gorev": "qa",
                "soru": soru,
                "pasajlar": [{"id": k, "metin": b.metin} for k, b in pasajlar.items()],
            },
        )
    except CiktiGecersiz as e:
        return {
            "soru": soru,
            "yanitsiz": True,
            "yanit": "",
            "kaynak": None,
            "dogrudan_alinti": "",
            "sadakat_gostergesi": None,
            "en_iyi_kapsam": en_iyi_kapsam,
            "llm_cagri": ajan.llm_cagri_sayisi,
            "model": llm.name,
            "ek_kaynak_onerisi": "Model geçerli yapıda kaynaklı yanıt döndüremedi; sorguyu netleştirin.",
            "uyarilar": [str(e)],
            "aday_pasajlar": [b.__dict__ for b in secilenler[:3]],
        }

    uyarilar: list[str] = []
    if ajan.yedek_uyarisi:
        uyarilar.append(ajan.yedek_uyarisi)

    secilen_bulgu = pasajlar.get((cikti.kaynak_pasaj or "").strip().upper())
    if cikti.yanitsiz or not cikti.yanit.strip() or secilen_bulgu is None:
        neden = (
            "Getirilen pasajlarda sorunun doğrudan yanıtı yer almıyor."
            if cikti.yanitsiz
            else "Model geçerli bir kaynak pasaj kimliği göstermediği için yanıt engellendi."
        )
        uyarilar.append(neden)
        return {
            "soru": soru,
            "yanitsiz": True,
            "yanit": "",
            "kaynak": None,
            "dogrudan_alinti": "",
            "sadakat_gostergesi": None,
            "en_iyi_kapsam": en_iyi_kapsam,
            "llm_cagri": ajan.llm_cagri_sayisi,
            "model": llm.name,
            "ek_kaynak_onerisi": (
                "Mevcut pasajlar sorunun yanıtını doğrudan içermiyor. Ek ders materyali yükleyebilir "
                "veya soruyu yüklü sayfaların kapsamına göre daraltabilirsiniz."
            ),
            "uyarilar": uyarilar,
            "aday_pasajlar": [b.__dict__ for b in secilenler[:3]],
        }

    alinti = cikti.dogrudan_alinti.strip()
    if not alinti or not icerir_mi(secilen_bulgu.metin, alinti):
        alinti = _en_yakin_cumle(soru, secilen_bulgu.metin)
        if cikti.dogrudan_alinti.strip():
            uyarilar.append("Modelin alıntısı pasajdaki en yakın doğrudan cümleyle eşleştirildi; sayfayı kontrol edin.")

    sadakat_skoru = round(sadakat(cikti.yanit, secilen_bulgu.metin), 3)
    if sadakat_skoru < 0.45:
        uyarilar.append(
            f"Otomatik kaynak sadakat göstergesi düşük (%{int(sadakat_skoru * 100)}); kaynak sayfayı manuel doğrulayın."
        )

    return {
        "soru": soru,
        "yanitsiz": False,
        "yanit": cikti.yanit.strip(),
        "kaynak": secilen_bulgu.kaynak(),
        "dogrudan_alinti": alinti,
        "sadakat_gostergesi": sadakat_skoru,
        "en_iyi_kapsam": en_iyi_kapsam,
        "llm_cagri": ajan.llm_cagri_sayisi,
        "model": llm.name,
        "ek_kaynak_onerisi": "",
        "uyarilar": uyarilar,
        "aday_pasajlar": [b.__dict__ for b in secilenler[:3]],
    }
