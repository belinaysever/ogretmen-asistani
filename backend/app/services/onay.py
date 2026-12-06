"""Taslak durum makinesi: yalnız izin verilen geçişler (rapor §4 Öğretmen onayı)."""
from app.models import TaslakDurumu as D

GECISLER: dict[str, set[str]] = {
    D.OLUSTURULDU: {D.ONAY_BEKLIYOR, D.YETERSIZ_KAYNAK},
    D.ONAY_BEKLIYOR: {D.DUZENLENDI, D.ONAYLANDI, D.REDDEDILDI},
    D.DUZENLENDI: {D.ONAYLANDI, D.REDDEDILDI, D.DUZENLENDI},
    D.ONAYLANDI: set(),
    D.REDDEDILDI: set(),
    D.YETERSIZ_KAYNAK: set(),
}

SON_DURUMLAR = {D.ONAYLANDI, D.REDDEDILDI, D.YETERSIZ_KAYNAK}


def gecis_gecerli_mi(mevcut: str, yeni: str) -> bool:
    return yeni in GECISLER.get(mevcut, set())
