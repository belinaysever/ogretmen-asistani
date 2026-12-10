"""Oturum açma (rapor §4: öğretmen web portalı ve öğrenci uygulaması farklı izinlerle işlem başlatır)."""
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Aktor, aktif_kullanici
from app.core.config import settings
from app.core.guvenlik import sifre_dogrula, sifre_hashle, token_uret
from app.core.roles import ROL_YETKILERI, Rol
from app.db.session import get_db
from app.models import Kullanici
from app.services import denetim

router = APIRouter(tags=["oturum"])

KILIT_DENEME, KILIT_SURE = 5, 600  # 10 dakikada 5 hatalı deneme -> geçici kilit
MAX_KILIT_KAYDI = 10_000
_hatalar: dict[str, deque] = defaultdict(deque)


class GirisIn(BaseModel):
    kullanici_adi: str = Field(min_length=1, max_length=60)
    sifre: str = Field(min_length=1, max_length=200)


def _hatalari_temizle(simdi: float) -> None:
    esik = simdi - KILIT_SURE
    silinecek = []
    for k, q in _hatalar.items():
        while q and q[0] < esik:
            q.popleft()
        if not q:
            silinecek.append(k)
    for k in silinecek:
        del _hatalar[k]
    if len(_hatalar) >= MAX_KILIT_KAYDI:
        en_eski = min(_hatalar, key=lambda k: _hatalar[k][-1])
        del _hatalar[en_eski]


def _kilitli(ad: str) -> bool:
    q = _hatalar.get(ad)
    if not q:
        return False
    esik = time.time() - KILIT_SURE
    while q and q[0] < esik:
        q.popleft()
    if not q:
        _hatalar.pop(ad, None)
        return False
    return len(q) >= KILIT_DENEME


def _ben(k: Kullanici) -> dict:
    return {"id": k.id, "ad": k.ad, "rol": k.rol, "kullanici_adi": k.kullanici_adi,
            "yetkiler": sorted(ROL_YETKILERI.get(Rol(k.rol), set()))}


@router.post("/oturum/giris")
def giris(veri: GirisIn, request: Request, db: Session = Depends(get_db)):
    ad = veri.kullanici_adi.strip().lower()
    if _kilitli(ad):
        raise HTTPException(429, "Çok fazla hatalı deneme. 10 dakika sonra tekrar deneyin.")
    k = db.query(Kullanici).filter(Kullanici.kullanici_adi == ad).first()
    if k is None or not k.aktif or not sifre_dogrula(veri.sifre, k.sifre_hash):
        simdi = time.time()
        if len(_hatalar) >= MAX_KILIT_KAYDI and ad not in _hatalar:
            _hatalari_temizle(simdi)
        _hatalar[ad].append(simdi)
        denetim.kaydet(db, "oturum_ac", k.rol if k else "bilinmiyor", k.id if k else None,
                       sonuc="reddedildi", ayrinti={"kullanici_adi": ad[:60]})
        request.state.denetlendi = True
        # Hangi bilginin yanlış olduğu söylenmez (kullanıcı adı tahminini zorlaştırır)
        raise HTTPException(401, "Kullanıcı adı veya şifre hatalı.")
    _hatalar.pop(ad, None)
    denetim.kaydet(db, "oturum_ac", k.rol, k.id)
    return {"token": token_uret(k.id), "kullanici": _ben(k),
            "sure_dakika": settings.token_sure_dakika}


@router.get("/oturum/demo-hesaplar")
def demo_hesaplar(db: Session = Depends(get_db)):
    """Yalnız geliştirmede: giriş ekranında örnek hesapları göstermek için. Şifre döndürmez."""
    if settings.app_env != "development":
        raise HTTPException(404)
    return [{"kullanici_adi": k.kullanici_adi, "ad": k.ad, "rol": k.rol}
            for k in db.query(Kullanici).order_by(Kullanici.id).limit(10)]


@router.get("/ben")
def ben(aktor: Aktor = Depends(aktif_kullanici), db: Session = Depends(get_db)):
    return _ben(db.get(Kullanici, aktor.kullanici_id))


class SifreDegistirIn(BaseModel):
    mevcut_sifre: str = Field(min_length=1, max_length=200)
    yeni_sifre: str = Field(min_length=6, max_length=200)


@router.post("/ben/sifre")
def sifre_degistir(
    veri: SifreDegistirIn,
    request: Request,
    aktor: Aktor = Depends(aktif_kullanici),
    db: Session = Depends(get_db),
):
    k = db.get(Kullanici, aktor.kullanici_id)
    if not sifre_dogrula(veri.mevcut_sifre, k.sifre_hash):
        denetim.kaydet(db, "sifre_degistir", aktor.rol, aktor.kullanici_id,
                       sonuc="reddedildi", ayrinti={"neden": "mevcut şifre hatalı"})
        request.state.denetlendi = True
        raise HTTPException(401, "Mevcut şifreniz hatalı.")
    k.sifre_hash = sifre_hashle(veri.yeni_sifre)
    db.commit()
    denetim.kaydet(db, "sifre_degistir", aktor.rol, aktor.kullanici_id)
    return {"durum": "guncellendi"}
