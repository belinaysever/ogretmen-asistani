from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import Aktor, yetki_gerekli
from app.core.roles import Rol, Yetki
from app.db.session import get_db
from app.models import DenetimKaydi

router = APIRouter(tags=["denetim"])


@router.get("/denetim")
def denetim_kayitlari(limit: int = 100, sonuc: str | None = None,
                      aktor: Aktor = Depends(yetki_gerekli(Yetki.DENETIM_GOR)),
                      db: Session = Depends(get_db)):
    """Yönetici tüm kayıtları, öğretmen yalnız kendi işlemlerini görür."""
    q = db.query(DenetimKaydi)
    if aktor.rol != Rol.YONETICI:
        q = q.filter(DenetimKaydi.kullanici_id == aktor.kullanici_id)
    if sonuc:
        q = q.filter(DenetimKaydi.sonuc == sonuc)
    return [
        {c.name: getattr(k, c.name) for c in DenetimKaydi.__table__.columns}
        for k in q.order_by(DenetimKaydi.id.desc()).limit(min(limit, 500))
    ]
