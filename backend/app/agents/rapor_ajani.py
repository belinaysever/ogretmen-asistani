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
from app.services.pedagoji import onyargi_ve_etiket_denetle

RAPOR_SABLONLARI: dict[str, dict[str, str]] = {
    "genel_gelisim": {
        "ad": "Dönem İçi Genel Gelişim Şablonu",
        "yonerge": (
            "Dengeli bir dönem içi değerlendirme yaz: önce olumlu akademik/sınıf içi ilerlemeleri, "
            "ardından destek gerektiren alanları ve varsa eksik kayıt bilgisini nazikçe özetle."
        ),
    },
    "odev_katilim": {
        "ad": "Ödev ve Ders Katılımı Odaklı Şablon",
        "yonerge": (
            "Özellikle ödev teslim düzeni (zamanında/geç teslim kayıtları), ders içi gözlemler ve "
            "çalışma sorumluluğu üzerinde dur; sayısal verileri özettekiyle birebir tutarlı aktar."
        ),
    },
    "destek_isbirligi": {
        "ad": "Destek ve Veli İş Birliği Şablonu",
        "yonerge": (
            "Öğrencinin güçlendirilmesi gereken konulara ve okul-aile iş birliğiyle evde uygulanabilecek "
            "yapıcı tekrar/takip önerilerine odaklan; kesinlikle etiketleyici ifade kullanma."
        ),
    },
}

SYSTEM = """Sen bir öğretmen asistanısın ve yalnızca VELİ RAPORU TASLAĞI hazırlarsın.
Sana bir öğrencinin kayıtlarından hesaplanmış ÖZET ve seçilen RAPOR ŞABLONU verilecek.
- "veli_metni" mutlaka "Sayın veli," hitabıyla başlamalıdır.
- Yalnız özetteki bilgileri ve sayıları kullan; yeni sayı, tahmin veya etiket üretme.
- Yargılayıcı, kıyaslayıcı veya teşhis koyan ifadeler kullanma ("tembel", "başarısız" vb.).
- Diğer öğrencilerden ve kişisel bilgilerden söz etme.
- Eksik verileri açıkça belirt ve seçilen şablonun odak yönergesine uy.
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
        sablon_kodu = girdi.get("sablon") or "genel_gelisim"
        if sablon_kodu not in RAPOR_SABLONLARI:
            sablon_kodu = "genel_gelisim"
        sablon_bilgi = RAPOR_SABLONLARI[sablon_kodu]
        # Modele takma kimlik bile gönderilmez (veri minimizasyonu).
        prompt = (
            f"RAPOR ŞABLONU: {sablon_bilgi['ad']}\n"
            f"ŞABLON YÖNERGESİ: {sablon_bilgi['yonerge']}\n\n"
            f"ÖZET (JSON):\n{model_ozeti}"
        )
        cikti = self.json_uret(
            SYSTEM, prompt, RaporCiktisi,
            {"gorev": "rapor", "ozet": ozet, "sablon": sablon_kodu, "sablon_adi": sablon_bilgi["ad"]},
        )

        uyarilar = []
        izinli = _sayilar(str(model_ozeti))
        dogrulanamayan = _sayilar(cikti.veli_metni) - izinli
        if dogrulanamayan:
            uyarilar.append(
                "Veli metninde kayıtlarda karşılığı olmayan sayılar var: "
                + ", ".join(sorted(dogrulanamayan)) + ". Kontrol edin."
            )
        pedagoji_uyarilari = onyargi_ve_etiket_denetle(cikti.veli_metni)
        uyarilar.extend(pedagoji_uyarilari)
        if maskelenen:
            uyarilar.append(f"Kayıtlarda {len(maskelenen)} kişisel veri maskelendi "
                            f"({', '.join(sorted(set(maskelenen)))}); kaynak gözlemleri gözden geçirin.")
        if not girdi["kayitlar"]:
            uyarilar.append("Öğrenciye ait kayıt yok; rapor anlamlı olmayabilir.")
        uyarilar.append("Rapor veliye otomatik gönderilmez; onaydan sonra öğretmen paylaşır.")

        return AjanSonucu(
            taslak={
                **cikti.model_dump(),
                "ozet": model_ozeti,
                "ogrenci": hedef,
                "sablon": sablon_kodu,
                "sablon_adi": sablon_bilgi["ad"],
            },
            uyarilar=uyarilar,
            belirsiz=bool(dogrulanamayan) or bool(pedagoji_uyarilari),
        )
