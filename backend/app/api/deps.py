"""Kimlik ve yetki bağımlılıkları.

Kimlik `Authorization: Bearer <oturum anahtarı>` başlığından gelir (POST /oturum/giris).
Rol anahtarda taşınmaz; her istekte veritabanından okunur, böylece rol değişikliği
veya hesabın kapatılması anında geçerli olur.
"""
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.guvenlik import token_coz
from app.core.roles import Yetki, yetkisi_var
from app.db.session import get_db
from app.models import Kullanici
from app.services import denetim


@dataclass
class Aktor:
    kullanici_id: int
    rol: str
    ad: str


def _kimlik(request: Request) -> int | None:
    yetki = request.headers.get("authorization", "")
    if yetki.lower().startswith("bearer "):
        kimlik = token_coz(yetki[7:].strip())
        if kimlik is None:
            raise HTTPException(401, "Oturum geçersiz veya süresi doldu; yeniden giriş yapın.")
        return kimlik
    if settings.gelistirme_kimlik_basligi and settings.app_env == "development":
        ham = request.headers.get("x-kullanici-id", "")
        if ham.isdigit():
            return int(ham)
    return None


def aktif_kullanici(request: Request, db: Session = Depends(get_db)) -> Aktor:
    kimlik = _kimlik(request)
    if kimlik is None:
        raise HTTPException(401, "Giriş gerekli.")
    k = db.get(Kullanici, kimlik)
    if k is None or not k.aktif:
        raise HTTPException(401, "Kullanıcı bulunamadı veya hesap kapalı.")
    request.state.aktor_id = k.id
    return Aktor(k.id, k.rol, k.ad)


def yetki_gerekli(yetki: Yetki):
    def _kontrol(aktor: Aktor = Depends(aktif_kullanici), db: Session = Depends(get_db)) -> Aktor:
        if not yetkisi_var(aktor.rol, yetki):
            denetim.kaydet(db, str(yetki), aktor.rol, aktor.kullanici_id, sonuc="reddedildi",
                           ayrinti={"neden": "rol yetkisi yok"})
            raise HTTPException(403, f"'{aktor.rol}' rolünün '{yetki}' yetkisi yok")
        return aktor

    return _kontrol
