"""Analiz & Rapor Ajanı (rapor §5c).

Yalnız erişim izni olan TEK öğrencinin kayıtlarını görür. Önce deterministik özet çıkarılır,
model yalnız bu özeti veliye uygun dile çevirir; özette olmayan sayı kullanılırsa uyarı verilir.
Rapor veliye otomatik GÖNDERİLMEZ; öğretmen onayından sonra yalnız önizleme/dışa aktarım vardır.
"""
import re

from pydantic import BaseModel

from app.agents.base import Ajan, AjanSonucu
from app.core.roles import Yetki
from app.services.analiz import ozet_cikar
from app.services.maskeleme import maskele

SYSTEM = """Sen bir öğretmen asistanısın ve yalnızca VELİ RAPORU TASLAĞI hazırlarsın.
Sana bir öğrencinin kayıtlarından hesaplanmış ÖZET verilecek.
- Yalnız özetteki bilgileri ve sayıları kullan; yeni sayı, tahmin veya etiket üretme.
- Yargılayıcı, kıyaslayıcı veya teşhis koyan ifadeler kullanma ("tembel", "başarısız" vb.).
- Diğer öğrencilerden ve kişisel bilgilerden söz etme.
- Eksik verileri açıkça belirt.
Yalnız şu JSON'u döndür:
{"olumlu_gelismeler": ["..."], "destek_alanlari": ["..."], "eksik_veriler": ["..."], "veli_metni": "..."}"""


class RaporCiktisi(BaseModel):
    olumlu_gelismeler: list[str] = []
    destek_alanlari: list[str] = []
    eksik_veriler: list[str] = []
    veli_metni: str


def _sayilar(metin: str) -> set[str]:
    """Metindeki sayıları karşılaştırılabilir biçimde döndürür ("70.0" == "70", "62,5" == "62.5")."""
    sonuc = set()
    for s in re.findall(r"\d+(?:[.,]\d+)?", metin):
        x = float(s.replace(",", "."))
        sonuc.add(str(int(x)) if x == int(x) else str(x))
    return sonuc


class RaporAjani(Ajan):
    ad = "analiz_rapor"
    gerekli_yetki = Yetki.RAPOR_TASLAGI_OLUSTUR
    ogrenci_verisi_isler = True

    def calistir(self, girdi: dict) -> AjanSonucu:
        # girdi: ogrenci_takma_kimligi, kayitlar: [{ogrenci_takma_kimligi, tarih, ders, tur, deger}]
        hedef = girdi["ogrenci_takma_kimligi"]
        if any(k.get("ogrenci_takma_kimligi") != hedef for k in girdi["kayitlar"]):
            raise PermissionError("Çapraz öğrenci erişimi yasak: kayıtlar tek öğrenciye ait olmalı")

        kayitlar, maskelenen = [], []
        for k in girdi["kayitlar"]:
            deger, turler = maskele(str(k["deger"]), hedef)
            kayitlar.append({**k, "deger": deger})
            maskelenen += turler
        ozet = ozet_cikar(kayitlar)
        model_ozeti = {k: v for k, v in ozet.items() if not k.startswith("_")}
        # Modele takma kimlik bile gönderilmez (veri minimizasyonu).
        prompt = f"ÖZET (JSON):\n{model_ozeti}"
        cikti = self.json_uret(SYSTEM, prompt, RaporCiktisi, {"gorev": "rapor", "ozet": ozet})

        uyarilar = []
        izinli = _sayilar(str(model_ozeti))
        dogrulanamayan = _sayilar(cikti.veli_metni) - izinli
        if dogrulanamayan:
            uyarilar.append(
                "Veli metninde kayıtlarda karşılığı olmayan sayılar var: "
                + ", ".join(sorted(dogrulanamayan)) + ". Kontrol edin."
            )
        if maskelenen:
            uyarilar.append(f"Kayıtlarda {len(maskelenen)} kişisel veri maskelendi "
                            f"({', '.join(sorted(set(maskelenen)))}); kaynak gözlemleri gözden geçirin.")
        if not girdi["kayitlar"]:
            uyarilar.append("Öğrenciye ait kayıt yok; rapor anlamlı olmayabilir.")
        uyarilar.append("Rapor veliye otomatik gönderilmez; onaydan sonra öğretmen paylaşır.")

        return AjanSonucu(
            taslak={**cikti.model_dump(), "ozet": model_ozeti, "ogrenci": hedef},
            uyarilar=uyarilar,
            belirsiz=bool(dogrulanamayan),
        )
