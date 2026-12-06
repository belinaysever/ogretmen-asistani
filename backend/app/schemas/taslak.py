from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TaslakOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    gorev: str
    ders_id: int | None
    hedef_tur: str
    hedef_id: int | None
    taslak_metni: dict
    kaynaklar: list
    uyarilar: list
    belirsiz: bool
    durum: str
    olusturan_ajan: str
    model: str
    duzenleme_sayisi: int
    onaylayan_id: int | None
    olusturma: datetime | None = None


class TaslakGuncelle(BaseModel):
    """Öğretmen kararı: duzenlendi | onaylandi | reddedildi. İsteğe bağlı düzenlenmiş içerik."""

    durum: str
    taslak_metni: dict | None = None
    aciklama: str = ""
