"""Ödev Değerlendirme Ajanı (rapor §5b).

Her rubrik ölçütü için kanıt, puan önerisi ve gerekçe üretir. Notu KESİNLEŞTİRMEZ:
nihai not yalnız öğretmenin ayrı onayıyla (POST /teslimler/{id}/kesinlestir) oluşur.
"""
from pydantic import BaseModel

from app.agents.base import Ajan, AjanSonucu
from app.core.roles import Yetki
from app.rag.metin import icerir_mi, normalize
from app.services.pedagoji import (
    duzey_uygunlugu_denetle,
    onyargi_ve_etiket_denetle,
    rubrik_sapmasi_denetle,
)

SYSTEM = """Sen bir öğretmen asistanısın ve yalnızca DEĞERLENDİRME TASLAĞI hazırlarsın.
Öğrenci yanıtını verilen rubriğin HER ölçütü için ayrı ayrı değerlendir.
- "kanit": öğrenci yanıtından AYNEN alıntı (yanıtta yoksa boş bırak ve belirsiz=true yap).
- "puan_onerisi": 0 ile ölçütün maksimum puanı arasında.
- "gerekce": puanın ölçüt açıklamasına göre kısa gerekçesi.
- Emin değilsen "belirsiz": true.
- "genel_geri_bildirim": öğrenciye yönelik, yapıcı ve sınıf düzeyine uygun 2-3 cümle.
Yalnız şu JSON'u döndür:
{"olcutler": [{"olcut": "...", "kanit": "...", "puan_onerisi": 0, "gerekce": "...", "belirsiz": false}],
 "genel_geri_bildirim": "..."}"""


class OlcutDegerlendirme(BaseModel):
    olcut: str
    kanit: str = ""
    puan_onerisi: float
    gerekce: str = ""
    belirsiz: bool = False


class DegerlendirmeCiktisi(BaseModel):
    olcutler: list[OlcutDegerlendirme]
    genel_geri_bildirim: str = ""


def agirlikli_toplam(olcutler: list[dict]) -> float:
    """Ölçüt puanlarını ağırlıklara göre 100 üzerinden toplar."""
    toplam_agirlik = sum(o["agirlik"] for o in olcutler) or 1
    puan = sum((o["puan_onerisi"] or 0) / o["max_puan"] * o["agirlik"] for o in olcutler)
    return round(puan / toplam_agirlik * 100, 1)


class DegerlendirmeAjani(Ajan):
    ad = "odev_degerlendirme"
    gerekli_yetki = Yetki.DEGERLENDIRME_TASLAGI_OLUSTUR
    ogrenci_verisi_isler = True

    def calistir(self, girdi: dict) -> AjanSonucu:
        # girdi: yanit, kazanim, odev_basligi, olcutler: [{id, olcut, agirlik, max_puan, aciklama}]
        rubrik = girdi["olcutler"]
        rubrik_metni = "\n".join(
            f"- {o['olcut']} (ağırlık {o['agirlik']}, en fazla {o['max_puan']} puan): {o['aciklama']}"
            for o in rubrik
        )
        prompt = (
            f"Ödev: {girdi['odev_basligi']}\nKazanım: {girdi.get('kazanim') or '-'}\n"
            f"RUBRİK:\n{rubrik_metni}\n\nÖĞRENCİ YANITI:\n{girdi['yanit']}"
        )
        baglam = {"gorev": "degerlendirme", "yanit": girdi["yanit"], "olcutler": rubrik}
        cikti = self.json_uret(SYSTEM, prompt, DegerlendirmeCiktisi, baglam)

        gelen = {normalize(o.olcut): o for o in cikti.olcutler}
        uyarilar: list[str] = []
        olcutler: list[dict] = []
        for r in rubrik:
            o = gelen.pop(normalize(r["olcut"]), None)
            if o is None:
                uyarilar.append(f"'{r['olcut']}' ölçütü model tarafından değerlendirilmedi.")
                olcutler.append({**r, "kanit": "", "puan_onerisi": None,
                                 "gerekce": "Değerlendirilmedi; öğretmen puanlamalı.", "belirsiz": True})
                continue
            puan, belirsiz = o.puan_onerisi, o.belirsiz
            if not 0 <= puan <= r["max_puan"]:
                uyarilar.append(f"'{r['olcut']}' puanı aralık dışıydı ({puan}); sınıra çekildi.")
                puan, belirsiz = min(max(puan, 0), r["max_puan"]), True
            if o.kanit and not icerir_mi(girdi["yanit"], o.kanit):
                uyarilar.append(f"'{r['olcut']}' için gösterilen kanıt öğrenci yanıtında yok.")
                belirsiz = True
            if not o.kanit:
                belirsiz = True
            olcutler.append({**r, "kanit": o.kanit, "puan_onerisi": puan,
                             "gerekce": o.gerekce, "belirsiz": belirsiz})
        for fazla in gelen.values():
            uyarilar.append(f"Rubrikte olmayan '{fazla.olcut}' ölçütü yok sayıldı.")

        sinif = int(girdi.get("sinif") or 5)
        tum_geri_bildirim = " ".join(
            [cikti.genel_geri_bildirim] + [o["gerekce"] for o in olcutler if o.get("gerekce")]
        )
        pedagoji_uyarilari = (
            onyargi_ve_etiket_denetle(tum_geri_bildirim)
            + duzey_uygunlugu_denetle(cikti.genel_geri_bildirim, sinif=sinif)
            + rubrik_sapmasi_denetle(olcutler)
        )
        uyarilar.extend(pedagoji_uyarilari)

        uyarilar.append("Puanlar öneridir; nihai not öğretmenin ayrı onayıyla kesinleşir.")
        return AjanSonucu(
            taslak={
                "olcutler": olcutler,
                "toplam_oneri": agirlikli_toplam(olcutler),
                "genel_geri_bildirim": cikti.genel_geri_bildirim,
            },
            uyarilar=uyarilar,
            belirsiz=any(o["belirsiz"] for o in olcutler) or bool(pedagoji_uyarilari),
        )
