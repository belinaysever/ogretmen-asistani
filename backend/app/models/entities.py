"""Veri şeması (rapor §6). Öğrenci yalnız takma kimlikle temsil edilir."""
import copy
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    event,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Kullanici(Base):
    __tablename__ = "kullanici"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(String(60), unique=True)
    sifre_hash: Mapped[str] = mapped_column(String(200))
    ad: Mapped[str] = mapped_column(String(120))
    rol: Mapped[str] = mapped_column(String(20))  # app.core.roles.Rol
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)


class Ders(Base):
    __tablename__ = "ders"
    id: Mapped[int] = mapped_column(primary_key=True)
    ad: Mapped[str] = mapped_column(String(120))
    sinif: Mapped[int] = mapped_column(Integer)
    ogretmen_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id"))


class DersBelgesi(Base):
    """Öğretmen ders materyali (PDF, yıllık plan, kitap). Aynı ada yeni dosya yüklenirse sürüm artar."""

    __tablename__ = "ders_belgesi"
    id: Mapped[int] = mapped_column(primary_key=True)
    ders_id: Mapped[int] = mapped_column(ForeignKey("ders.id"))
    dosya_adi: Mapped[str] = mapped_column(String(255))
    materyal_turu: Mapped[str] = mapped_column(
        String(30), default="ders_notu", server_default="ders_notu"
    )  # ders_notu | ders_kitabi | yillik_plan
    surum: Mapped[int] = mapped_column(Integer, default=1)
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)
    sayfa_sayisi: Mapped[int] = mapped_column(Integer, default=0)
    metin_yok_sayfalar: Mapped[list] = mapped_column(JSON, default=list)
    kaynak_haklari: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    yukleyen_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id"))
    olusturma: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Pasaj(Base):
    """İndekslenen metin parçası; atıflar belge + sürüm + sayfaya bağlanır."""

    __tablename__ = "pasaj"
    id: Mapped[int] = mapped_column(primary_key=True)
    belge_id: Mapped[int] = mapped_column(ForeignKey("ders_belgesi.id", ondelete="CASCADE"))
    ders_id: Mapped[int] = mapped_column(ForeignKey("ders.id"), index=True)
    sayfa: Mapped[int] = mapped_column(Integer)
    surum: Mapped[int] = mapped_column(Integer)
    sira: Mapped[int] = mapped_column(Integer)
    metin: Mapped[str] = mapped_column(Text)


class Kazanim(Base):
    __tablename__ = "kazanim"
    id: Mapped[int] = mapped_column(primary_key=True)
    ders_id: Mapped[int] = mapped_column(ForeignKey("ders.id"))
    sinif: Mapped[int] = mapped_column(Integer)
    kod: Mapped[str] = mapped_column(String(40), default="")
    kazanim_metni: Mapped[str] = mapped_column(Text)


class Soru(Base):
    """Öğretmen onayıyla yayımlanmış soru havuzu kaydı."""

    __tablename__ = "soru"
    id: Mapped[int] = mapped_column(primary_key=True)
    ders_id: Mapped[int] = mapped_column(ForeignKey("ders.id"))
    kazanim_id: Mapped[int | None] = mapped_column(ForeignKey("kazanim.id"), nullable=True)
    taslak_id: Mapped[int] = mapped_column(ForeignKey("taslak.id"))
    soru_turu: Mapped[str] = mapped_column(String(30))
    zorluk: Mapped[str] = mapped_column(String(20))
    metin: Mapped[str] = mapped_column(Text)
    secenekler: Mapped[list] = mapped_column(JSON, default=list)
    cevap: Mapped[str] = mapped_column(Text)
    kaynak: Mapped[dict] = mapped_column(JSON, default=dict)
    yayimlayan_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id"))
    # Sürüm: düzenleme yeni satır açar, eskisi arşive düşer (rapor §10 "sürümlü soru havuzu")
    kok_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    surum: Mapped[int] = mapped_column(Integer, default=1)
    onceki_id: Mapped[int | None] = mapped_column(ForeignKey("soru.id"), nullable=True)
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)
    degisiklik_notu: Mapped[str] = mapped_column(String(300), default="")
    olusturma: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Rubrik(Base):
    __tablename__ = "rubrik"
    id: Mapped[int] = mapped_column(primary_key=True)
    ad: Mapped[str] = mapped_column(String(200))
    ders_id: Mapped[int] = mapped_column(ForeignKey("ders.id"))
    olcutler: Mapped[list["RubrikOlcutu"]] = relationship(
        cascade="all, delete-orphan", order_by="RubrikOlcutu.id", lazy="selectin"
    )


class RubrikOlcutu(Base):
    __tablename__ = "rubrik_olcutu"
    id: Mapped[int] = mapped_column(primary_key=True)
    rubrik_id: Mapped[int] = mapped_column(ForeignKey("rubrik.id"))
    olcut: Mapped[str] = mapped_column(String(200))
    agirlik: Mapped[float] = mapped_column(Float)
    max_puan: Mapped[float] = mapped_column(Float, default=10)
    aciklama: Mapped[str] = mapped_column(Text, default="")


class Odev(Base):
    __tablename__ = "odev"
    id: Mapped[int] = mapped_column(primary_key=True)
    ders_id: Mapped[int] = mapped_column(ForeignKey("ders.id"))
    baslik: Mapped[str] = mapped_column(String(200))
    aciklama: Mapped[str] = mapped_column(Text, default="")
    kazanim_id: Mapped[int | None] = mapped_column(ForeignKey("kazanim.id"), nullable=True)
    rubrik_id: Mapped[int] = mapped_column(ForeignKey("rubrik.id"))
    son_teslim_tarihi: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Ogrenci(Base):
    __tablename__ = "ogrenci"
    id: Mapped[int] = mapped_column(primary_key=True)
    takma_kimlik: Mapped[str] = mapped_column(String(40), unique=True)
    sinif: Mapped[int] = mapped_column(Integer)
    kullanici_id: Mapped[int | None] = mapped_column(ForeignKey("kullanici.id"), nullable=True)


class DersKaydi(Base):
    __tablename__ = "ders_kaydi"
    __table_args__ = (UniqueConstraint("ogrenci_id", "ders_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    ogrenci_id: Mapped[int] = mapped_column(ForeignKey("ogrenci.id"))
    ders_id: Mapped[int] = mapped_column(ForeignKey("ders.id"))


class Teslim(Base):
    __tablename__ = "teslim"
    __table_args__ = (UniqueConstraint("odev_id", "ogrenci_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    odev_id: Mapped[int] = mapped_column(ForeignKey("odev.id"))
    ogrenci_id: Mapped[int] = mapped_column(ForeignKey("ogrenci.id"))
    yanit: Mapped[str] = mapped_column(Text)
    tarih: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class NotKaydi(Base):
    """Kesinleşmiş not: yalnız öğretmenin ayrı ve açık onayıyla oluşur."""

    __tablename__ = "not_kaydi"
    id: Mapped[int] = mapped_column(primary_key=True)
    teslim_id: Mapped[int] = mapped_column(ForeignKey("teslim.id"), unique=True)
    puan: Mapped[float] = mapped_column(Float)
    olcut_puanlari: Mapped[list] = mapped_column(JSON, default=list)
    kesinlestiren_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id"))
    tarih: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class OgrenciKaydi(Base):
    """Not / teslim / öğretmen gözlemi kayıtları (rapor ajanının tek veri kaynağı)."""

    __tablename__ = "ogrenci_kaydi"
    id: Mapped[int] = mapped_column(primary_key=True)
    ogrenci_id: Mapped[int] = mapped_column(ForeignKey("ogrenci.id"), index=True)
    ders_id: Mapped[int] = mapped_column(ForeignKey("ders.id"))
    tarih: Mapped[datetime] = mapped_column(DateTime)
    tur: Mapped[str] = mapped_column(String(20))  # not | teslim | gozlem
    deger: Mapped[str] = mapped_column(Text)
    kaynak_teslim_id: Mapped[int | None] = mapped_column(
        ForeignKey("teslim.id", ondelete="SET NULL"), nullable=True, index=True
    )


class TaslakDurumu(StrEnum):
    OLUSTURULDU = "olusturuldu"
    ONAY_BEKLIYOR = "ogretmen_onayi_bekliyor"
    DUZENLENDI = "duzenlendi"
    ONAYLANDI = "onaylandi"
    REDDEDILDI = "reddedildi"
    YETERSIZ_KAYNAK = "yetersiz_kaynak"


class Taslak(Base):
    __tablename__ = "taslak"
    id: Mapped[int] = mapped_column(primary_key=True)
    gorev: Mapped[str] = mapped_column(String(40))  # soru | degerlendirme | rapor
    ders_id: Mapped[int | None] = mapped_column(ForeignKey("ders.id"), nullable=True)
    hedef_tur: Mapped[str] = mapped_column(String(20), default="")  # teslim | ogrenci
    hedef_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    taslak_metni: Mapped[dict] = mapped_column(JSON)
    kaynaklar: Mapped[list] = mapped_column(JSON, default=list)
    uyarilar: Mapped[list] = mapped_column(JSON, default=list)
    belirsiz: Mapped[bool] = mapped_column(Boolean, default=False)
    durum: Mapped[str] = mapped_column(String(40), default=TaslakDurumu.ONAY_BEKLIYOR)
    olusturan_ajan: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(60), default="")
    olusturan_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id"))
    onaylayan_id: Mapped[int | None] = mapped_column(ForeignKey("kullanici.id"), nullable=True)
    duzenleme_sayisi: Mapped[int] = mapped_column(Integer, default=0)  # RQ2: düzeltme oranı
    # RQ2: modelin ilk çıktısı değiştirilmeden saklanır (öğretmen düzeltmesiyle karşılaştırma için)
    ilk_taslak_metni: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # RQ3: öğretmenin onay/red kararını verdiği an
    karar_tarihi: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    olusturma: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    guncelleme: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


@event.listens_for(Taslak, "before_insert")
def _ilk_metni_sakla(_mapper, _conn, taslak: "Taslak") -> None:
    if taslak.ilk_taslak_metni is None:
        taslak.ilk_taslak_metni = copy.deepcopy(taslak.taslak_metni)


class DenetimKaydi(Base):
    __tablename__ = "denetim_kaydi"
    id: Mapped[int] = mapped_column(primary_key=True)
    islem: Mapped[str] = mapped_column(String(80))
    kullanici_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rol: Mapped[str] = mapped_column(String(20))
    hedef: Mapped[str] = mapped_column(String(120), default="")
    kaynak_surumu: Mapped[str] = mapped_column(String(80), default="")
    onay: Mapped[str] = mapped_column(String(40), default="")
    sonuc: Mapped[str] = mapped_column(String(20), default="basarili")  # basarili | reddedildi
    ayrinti: Mapped[dict] = mapped_column(JSON, default=dict)
    tarih: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
