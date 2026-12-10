from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Orm(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class KullaniciOut(Orm):
    id: int
    ad: str
    rol: str


class DersIn(BaseModel):
    ad: str = Field(min_length=2, max_length=120)
    sinif: int = Field(ge=1, le=12)


class DersOut(Orm):
    id: int
    ad: str
    sinif: int
    ogretmen_id: int


class KazanimIn(BaseModel):
    kod: str = ""
    kazanim_metni: str = Field(min_length=5)


class TopluKazanimIn(BaseModel):
    satirlar_metni: str = Field(min_length=5, max_length=30000)


class KazanimOut(Orm):
    id: int
    ders_id: int
    sinif: int
    kod: str
    kazanim_metni: str


class BelgeOut(Orm):
    id: int
    ders_id: int
    dosya_adi: str
    materyal_turu: str = "ders_notu"
    surum: int
    aktif: bool
    sayfa_sayisi: int
    metin_yok_sayfalar: list
    kaynak_haklari: str
    olusturma: datetime | None = None


class SoruIstegi(BaseModel):
    kazanim_id: int
    zorluk: str = "orta"
    soru_turu: str = "coktan_secmeli"
    adet: int = Field(3, ge=1, le=10)
    konu: str = ""


class SoruOut(Orm):
    id: int
    ders_id: int
    kazanim_id: int | None
    taslak_id: int
    soru_turu: str
    zorluk: str
    metin: str
    secenekler: list
    cevap: str
    kaynak: dict
    kok_id: int | None
    surum: int
    onceki_id: int | None
    aktif: bool
    degisiklik_notu: str
    olusturma: datetime | None = None


class OlcutIn(BaseModel):
    olcut: str = Field(min_length=2)
    agirlik: float = Field(gt=0)
    max_puan: float = Field(10, gt=0)
    aciklama: str = ""


class RubrikIn(BaseModel):
    ad: str = Field(min_length=2)
    olcutler: list[OlcutIn] = Field(min_length=1)


class OlcutOut(Orm):
    id: int
    olcut: str
    agirlik: float
    max_puan: float
    aciklama: str


class RubrikOut(Orm):
    id: int
    ad: str
    ders_id: int
    olcutler: list[OlcutOut]


class OdevIn(BaseModel):
    baslik: str = Field(min_length=2)
    aciklama: str = ""
    kazanim_id: int | None = None
    rubrik_id: int
    son_teslim_tarihi: datetime | None = None


class OdevOut(Orm):
    id: int
    ders_id: int
    baslik: str
    aciklama: str
    kazanim_id: int | None
    rubrik_id: int
    son_teslim_tarihi: datetime | None = None


class TeslimIn(BaseModel):
    yanit: str = Field(min_length=1, max_length=20000)


class KesinlestirIn(BaseModel):
    """Notun kesinleşmesi için öğretmenin açık onayı (onay=true) gerekir."""

    puan: float = Field(ge=0, le=100)
    olcut_puanlari: list[dict] = []
    onay: bool
