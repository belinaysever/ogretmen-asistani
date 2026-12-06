"""Kişisel veri maskeleme (rapor §9: veli raporlarında ihtiyaç dışı özel bilgi ve diğer
öğrencilere ait veriler maskeleme ve rol denetimiyle dışlanır).

Desen tabanlıdır: T.C. kimlik no, telefon, e-posta ve hedef öğrenci dışındaki takma kimlikler.
SINIRLILIK: Serbest metinde geçen gerçek kişi adlarını güvenilir biçimde tanımaz. Bu yüzden
gözlem girişinde öğretmenden ad yerine takma kimlik (OGR-xxx) kullanması istenir.
"""
import re

DESENLER: dict[str, re.Pattern] = {
    "eposta": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    "tc_kimlik": re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)"),
    "telefon": re.compile(r"(?<!\d)(?:\+?90[\s-]?)?0?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)"),
    "ogrenci_kimligi": re.compile(r"\bOGR-\d{3,}\b"),
}
ETIKET = {"eposta": "[E-POSTA]", "tc_kimlik": "[KİMLİK NO]", "telefon": "[TELEFON]",
          "ogrenci_kimligi": "[BAŞKA ÖĞRENCİ]"}


def maskele(metin: str, izinli_kimlik: str | None = None) -> tuple[str, list[str]]:
    """Metni maskeler; bulunan veri türlerini döndürür. izinli_kimlik: raporu yazılan öğrenci."""
    bulunan: list[str] = []
    for tur, desen in DESENLER.items():
        def degistir(m: re.Match, tur=tur) -> str:
            if tur == "ogrenci_kimligi" and m.group(0) == izinli_kimlik:
                return m.group(0)
            bulunan.append(tur)
            return ETIKET[tur]
        metin = desen.sub(degistir, metin)
    return metin, bulunan


def kisisel_veri_turleri(metin: str, izinli_kimlik: str | None = None) -> list[str]:
    return sorted(set(maskele(metin, izinli_kimlik)[1]))
