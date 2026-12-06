from sqlalchemy.orm import Session

from app.models import DenetimKaydi


def kaydet(
    db: Session,
    islem: str,
    rol: str,
    kullanici_id: int | None = None,
    *,
    commit: bool = True,
    **alanlar,
) -> None:
    """Her işlem (başarılı veya reddedilen) denetim kaydına yazılır (rapor §6, §9)."""
    db.add(DenetimKaydi(islem=islem, rol=rol, kullanici_id=kullanici_id, **alanlar))
    if commit:
        db.commit()
