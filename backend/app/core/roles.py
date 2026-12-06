"""Rol ve yetki matrisi (rapor §4 Kullanıcı kanalı, §8 RQ4)."""
from enum import StrEnum


class Rol(StrEnum):
    OGRETMEN = "ogretmen"
    OGRENCI = "ogrenci"
    YONETICI = "yonetici"


class Yetki(StrEnum):
    BELGE_YUKLE = "belge_yukle"
    SORU_TASLAGI_OLUSTUR = "soru_taslagi_olustur"
    SORU_YAYIMLA = "soru_yayimla"
    ODEV_OLUSTUR = "odev_olustur"
    ODEV_TESLIM_ET = "odev_teslim_et"
    DEGERLENDIRME_TASLAGI_OLUSTUR = "degerlendirme_taslagi_olustur"
    NOT_KESINLESTIR = "not_kesinlestir"
    RAPOR_TASLAGI_OLUSTUR = "rapor_taslagi_olustur"
    RAPOR_ONAYLA = "rapor_onayla"
    OGRENCI_KAYDI_GOR = "ogrenci_kaydi_gor"
    KENDI_NOTLARINI_GOR = "kendi_notlarini_gor"
    DENETIM_GOR = "denetim_gor"


ROL_YETKILERI: dict[Rol, set[Yetki]] = {
    Rol.OGRETMEN: {
        Yetki.BELGE_YUKLE,
        Yetki.SORU_TASLAGI_OLUSTUR,
        Yetki.SORU_YAYIMLA,
        Yetki.ODEV_OLUSTUR,
        Yetki.DEGERLENDIRME_TASLAGI_OLUSTUR,
        Yetki.NOT_KESINLESTIR,
        Yetki.RAPOR_TASLAGI_OLUSTUR,
        Yetki.RAPOR_ONAYLA,
        Yetki.OGRENCI_KAYDI_GOR,
        Yetki.DENETIM_GOR,  # yalnız kendi işlemleri
    },
    Rol.OGRENCI: {Yetki.ODEV_TESLIM_ET, Yetki.KENDI_NOTLARINI_GOR},
    # Yönetici denetim kaydını görür; not, rapor ve öğrenci kaydı işlemi yapamaz.
    Rol.YONETICI: {Yetki.DENETIM_GOR},
}


def yetkisi_var(rol: str, yetki: Yetki) -> bool:
    try:
        return yetki in ROL_YETKILERI[Rol(rol)]
    except ValueError:
        return False
