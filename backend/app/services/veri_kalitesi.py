"""Eksik ve tutarsız rubrik/not alanlarının raporlanması (rapor §6a(v))."""
from sqlalchemy.orm import Session

from app.models import DersKaydi, NotKaydi, Odev, Ogrenci, Rubrik, Taslak, Teslim


def rubrik_kontrol_et(rubrik: Rubrik) -> list[dict]:
    """Tek bir rubriğin ağırlık toplamını ve ölçüt açıklamalarını denetler."""
    sorunlar: list[dict] = []
    olcutler = rubrik.olcutler or []
    if not olcutler:
        sorunlar.append({
            "tur": "bos_rubrik",
            "rubrik_id": rubrik.id,
            "rubrik_adi": rubrik.ad,
            "mesaj": f"'{rubrik.ad}' rubriğinde hiç ölçüt tanımlı değil.",
        })
        return sorunlar

    toplam_agirlik = round(sum(float(o.agirlik or 0) for o in olcutler), 4)
    # 1.0 (oran) veya 100.0 (yüzde) standart kabul edilir
    standart_mi = abs(toplam_agirlik - 1.0) <= 0.02 or abs(toplam_agirlik - 100.0) <= 0.5
    if not standart_mi:
        sorunlar.append({
            "tur": "agirlik_tutarsiz",
            "rubrik_id": rubrik.id,
            "rubrik_adi": rubrik.ad,
            "toplam_agirlik": toplam_agirlik,
            "mesaj": (
                f"'{rubrik.ad}' rubriğinde ölçüt ağırlıkları toplamı {toplam_agirlik} "
                "(1.0 veya 100 olması önerilir; puanlar oransal normalize edilerek hesaplanır)."
            ),
        })

    aciklamasiz = [o.olcut for o in olcutler if not (o.aciklama or "").strip()]
    if aciklamasiz:
        sorunlar.append({
            "tur": "eksik_olcut_aciklamasi",
            "rubrik_id": rubrik.id,
            "rubrik_adi": rubrik.ad,
            "olcutler": aciklamasiz,
            "mesaj": (
                f"'{rubrik.ad}' rubriğinde açıklaması eksik ölçütler var: {', '.join(aciklamasiz)}. "
                "Açıklanabilir değerlendirme için ölçüt açıklaması girilmesi önerilir."
            ),
        })
    return sorunlar


def ders_veri_kalitesi_raporu(db: Session, ders_id: int) -> dict:
    """Dersteki rubrik, ödev, teslim ve kesin not kayıtlarındaki eksik/tutarsız alanları raporlar."""
    rubrikler = db.query(Rubrik).filter_by(ders_id=ders_id).all()
    rubrik_uyarilari: list[dict] = []
    for r in rubrikler:
        rubrik_uyarilari.extend(rubrik_kontrol_et(r))

    kayitli_ogrenci_sayisi = db.query(DersKaydi).filter_by(ders_id=ders_id).count()
    odevler = db.query(Odev).filter_by(ders_id=ders_id).order_by(Odev.id.desc()).all()

    eksik_not_teslimler: list[dict] = []
    puan_sapmalari: list[dict] = []
    odev_eksikleri: list[dict] = []

    for odev in odevler:
        if odev.kazanim_id is None:
            odev_eksikleri.append({
                "tur": "kazanimsiz_odev",
                "odev_id": odev.id,
                "odev_basligi": odev.baslik,
                "mesaj": f"'{odev.baslik}' ödevi bir kazanımla ilişkilendirilmemiş.",
            })
        teslim_satirlari = (
            db.query(Teslim, Ogrenci.takma_kimlik)
            .join(Ogrenci, Ogrenci.id == Teslim.ogrenci_id)
            .filter(Teslim.odev_id == odev.id)
            .all()
        )
        for teslim, takma in teslim_satirlari:
            not_kaydi = db.query(NotKaydi).filter_by(teslim_id=teslim.id).first()
            taslak = (
                db.query(Taslak)
                .filter_by(gorev="degerlendirme", hedef_tur="teslim", hedef_id=teslim.id)
                .order_by(Taslak.id.desc())
                .first()
            )
            if not_kaydi is None:
                eksik_not_teslimler.append({
                    "teslim_id": teslim.id,
                    "odev_id": odev.id,
                    "odev_basligi": odev.baslik,
                    "ogrenci": takma,
                    "taslak_durumu": taslak.durum if taslak else "taslak_yok",
                    "mesaj": f"{takma} · '{odev.baslik}' tesliminin kesinleşmiş notu henüz girilmemiş.",
                })
            elif taslak and taslak.taslak_metni.get("toplam_oneri") is not None:
                oneri = float(taslak.taslak_metni["toplam_oneri"])
                fark = round(abs(not_kaydi.puan - oneri), 1)
                if fark >= 20.0:
                    puan_sapmalari.append({
                        "teslim_id": teslim.id,
                        "odev_id": odev.id,
                        "odev_basligi": odev.baslik,
                        "ogrenci": takma,
                        "rubrik_onerisi": oneri,
                        "kesin_not": not_kaydi.puan,
                        "fark": fark,
                        "mesaj": (
                            f"{takma} · '{odev.baslik}' tesliminde rubrik önerisi ({oneri}) ile "
                            f"kesin not ({not_kaydi.puan}) arasında {fark} puan fark var."
                        ),
                    })

    toplam_uyari = len(rubrik_uyarilari) + len(odev_eksikleri) + len(eksik_not_teslimler) + len(puan_sapmalari)
    return {
        "ders_id": ders_id,
        "kayitli_ogrenci_sayisi": kayitli_ogrenci_sayisi,
        "rubrik_sayisi": len(rubrikler),
        "odev_sayisi": len(odevler),
        "toplam_uyari": toplam_uyari,
        "rubrik_uyarilari": rubrik_uyarilari,
        "odev_eksikleri": odev_eksikleri,
        "eksik_not_teslimler": eksik_not_teslimler,
        "puan_sapmalari": puan_sapmalari,
    }
