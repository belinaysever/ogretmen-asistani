"""Sunuma hazır zengin demo verisini yükler (mevcut test seed'ini bozmaz).

Kullanım (backend klasöründe):
    python scripts/demo_hazirla.py            # yalnızca vitrin verisi yoksa ekler
    python scripts/demo_hazirla.py --sifirla  # dev.db'yi sıfırlar ve taze demo verisi kurar
"""
import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app import models  # noqa: E402,F401
from app.db import gecis  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import (  # noqa: E402
    Ders, DersBelgesi, Kazanim, Kullanici, NotKaydi, Odev, Ogrenci, OgrenciKaydi, Pasaj,
    Rubrik, RubrikOlcutu, Soru, Taslak, TaslakDurumu, Teslim,
)
from app.rag.ingest import dosya_ozeti  # noqa: E402
from app.seed import ornek_veri_yukle  # noqa: E402
from app.services import denetim  # noqa: E402
from app.services.analiz import ozet_cikar  # noqa: E402
from app.services.belge_servisi import belge_ekle  # noqa: E402

MAT_NOTU = [
    # Sayfa 1
    "Birim kesir, payı 1 olan kesirdir ve bir bütünün eş parçalarından birini gösterir. "
    "Birim kesirlerde payda büyüdükçe kesrin değeri küçülür; örneğin 1/4 kesri 1/8 kesrinden büyüktür. "
    "Sayı doğrusunda bütün, payda kadar eş parçaya bölünerek birim kesirlerin yeri bulunur.",
    # Sayfa 2
    "Bir kesrin pay ve paydasının aynı sıfırdan farklı doğal sayı ile çarpılmasına genişletme, "
    "bölünmesine ise sadeleştirme denir. Genişletme ve sadeleştirme ile elde edilen kesirler "
    "aynı bütünün aynı miktarını gösterdiği için denk kesirlerdir. Örneğin 2/3 kesri 2 ile "
    "genişletildiğinde 4/6 denk kesri elde edilir.",
    # Sayfa 3
    "Paydaları eşit kesirlerde toplama veya çıkarma yapılırken paylar toplanır ya da çıkarılır, "
    "ortak payda aynen yazılır. Paydaları farklı kesirlerde işlem yapmadan önce genişletme veya "
    "sadeleştirme kullanılarak paydalar eşitlenir. Sonuç mümkünse en sade biçimde yazılır.",
]

MAT_KAZANIMLAR = [
    ("MAT-5-1", "Birim kesirleri sayı doğrusunda gösterir ve büyüklüklerine göre sıralar."),
    ("MAT-5-2", "Bir kesre denk kesirler oluşturur; genişletme ve sadeleştirme işlemlerini uygular."),
    ("MAT-5-3", "Paydaları eşit veya biri diğerinin katı olan kesirlerle toplama ve çıkarma yapar."),
]


def _utc_simdi() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def demo_vitrin_yukle(db: Session) -> bool:
    """Sunum için zengin, gerçekçi taslak/soru/not/rapor/denetim kayıtları ekler."""
    if db.query(Soru).first():
        return False

    ayse = db.query(Kullanici).filter_by(kullanici_adi="ayse").first()
    burak = db.query(Kullanici).filter_by(kullanici_adi="burak").first()
    ogr1_kul = db.query(Kullanici).filter_by(kullanici_adi="ogr001").first()
    fen = db.query(Ders).filter_by(ad="Fen Bilimleri").first()
    mat = db.query(Ders).filter_by(ad="Matematik").first()
    if not (ayse and fen and mat):
        return False

    simdi = _utc_simdi()

    # 1) Matematik dersi için belge, kazanımlar, rubrik ve son teslim tarihli ödev
    if not db.query(DersBelgesi).filter_by(ders_id=mat.id, dosya_adi="kesirler_ders_notu.pdf").first():
        belge_ekle(
            db, mat, "kesirler_ders_notu.pdf", MAT_NOTU,
            dosya_ozeti("\n".join(MAT_NOTU).encode()),
            "5. Sınıf Matematik Kesirler Ders Notu (Kurum İçi Materyal)",
            ayse.id,
        )
    if not db.query(Kazanim).filter_by(ders_id=mat.id).first():
        mat_kaz = [Kazanim(ders_id=mat.id, sinif=5, kod=k, kazanim_metni=m) for k, m in MAT_KAZANIMLAR]
        db.add_all(mat_kaz)
        db.flush()
    else:
        mat_kaz = db.query(Kazanim).filter_by(ders_id=mat.id).order_by(Kazanim.id).all()
    if not db.query(Odev).filter_by(ders_id=mat.id).first() and len(mat_kaz) >= 3:
        mat_rubrik = Rubrik(ad="Kesirler problem çözme rubriği", ders_id=mat.id, olcutler=[
            RubrikOlcutu(olcut="Payda eşitleme doğruluğu", agirlik=0.5, max_puan=10,
                         aciklama="Genişletme/sadeleştirme adımı hatasız uygulanmış."),
            RubrikOlcutu(olcut="İşlem ve sadeleştirme", agirlik=0.3, max_puan=10,
                         aciklama="Toplama/çıkarma doğru yapılmış ve sonuç en sade biçimde verilmiş."),
            RubrikOlcutu(olcut="Çözüm anlatımı", agirlik=0.2, max_puan=10,
                         aciklama="Çözüm adımları anlaşılır biçimde açıklanmış."),
        ])
        db.add(mat_rubrik)
        db.flush()
        db.add(Odev(
            ders_id=mat.id,
            baslik="Denk kesirler ve toplama işlemi",
            aciklama="2/3 + 1/6 işlemini payda eşitleme adımlarını açıklayarak çözünüz ve sonucu sadeleştiriniz.",
            kazanim_id=mat_kaz[2].id,
            rubrik_id=mat_rubrik.id,
            son_teslim_tarihi=simdi + timedelta(days=5),
        ))
        db.flush()

    # Fen ödevine de ileri tarihli son teslim tarihi ekle
    fen_odev = db.query(Odev).filter_by(ders_id=fen.id).first()
    if fen_odev and fen_odev.son_teslim_tarihi is None:
        fen_odev.son_teslim_tarihi = simdi + timedelta(days=3)

    # Fen pasajlarını al (sayfa 1, 2, 3)
    fen_belge = db.query(DersBelgesi).filter_by(ders_id=fen.id, aktif=True).first()
    pasajlar = {
        p.sayfa: p for p in db.query(Pasaj).filter_by(belge_id=fen_belge.id).all()
    }
    p1, p2, p3 = pasajlar[1], pasajlar[2], pasajlar[3]

    def kaynak_dict(p: Pasaj) -> dict:
        return {
            "pasaj_id": p.id, "belge_id": fen_belge.id,
            "dosya_adi": fen_belge.dosya_adi, "sayfa": p.sayfa, "surum": p.surum,
        }

    kaz1 = db.query(Kazanim).filter_by(ders_id=fen.id, kod="FEN-5-1").first()
    kaz2 = db.query(Kazanim).filter_by(ders_id=fen.id, kod="FEN-5-2").first()
    kaz4 = db.query(Kazanim).filter_by(ders_id=fen.id, kod="FEN-5-4").first()

    # 2) Onaylanmış soru taslağı -> 3 yayımlanmış soru (+ 1 soruda v1 -> v2 sürüm geçmişi)
    onayli_soru_sorulari = [
        {
            "id": "Q1",
            "soru": "Hücreyi dış ortamdan ayıran ve madde alışverişini kontrol eden temel yapı hangisidir?",
            "secenekler": ["Hücre zarı", "Sitoplazma", "Çekirdek", "Mitokondri"],
            "cevap_anahtari": "Hücre zarı",
            "kazanim_etiketi": "FEN-5-1",
            "kaynak_alinti": "Hücre zarı, hücreyi dış ortamdan ayırır ve madde alışverişini kontrol eder.",
            "kaynak": kaynak_dict(p1),
            "uyarilar": [],
        },
        {
            "id": "Q2",
            "soru": "Hücrenin yönetim merkezi olan ve kalıtım maddesini taşıyan kısım hangisidir?",
            "secenekler": ["Çekirdek", "Hücre duvarı", "Koful", "Kloroplast"],
            "cevap_anahtari": "Çekirdek",
            "kazanim_etiketi": "FEN-5-1",
            "kaynak_alinti": "Çekirdek, hücrenin yönetim merkezidir ve kalıtım maddesini taşır.",
            "kaynak": kaynak_dict(p1),
            "uyarilar": [],
        },
        {
            "id": "Q3",
            "soru": "Mikroskobun toplam büyütme değeri hangi iki parçanın değerleri kullanılarak hesaplanır? Açıklayınız.",
            "secenekler": [],
            "cevap_anahtari": "Oküler ile objektifin büyütme değerlerinin çarpımıyla bulunur.",
            "kazanim_etiketi": "FEN-5-3",
            "kaynak_alinti": "Mikroskobun büyütmesi, oküler ile objektifin büyütme değerlerinin çarpımıyla bulunur.",
            "kaynak": kaynak_dict(p3),
            "uyarilar": [],
        },
    ]
    onayli_soru_taslagi = Taslak(
        gorev="soru", ders_id=fen.id, hedef_tur="", hedef_id=None,
        taslak_metni={
            "sorular": onayli_soru_sorulari, "kazanim_id": kaz1.id, "kazanim_kodu": "FEN-5-1",
            "soru_turu": "coktan_secmeli", "zorluk": "orta", "sinif": 5,
        },
        kaynaklar=[kaynak_dict(p1), kaynak_dict(p3)],
        uyarilar=[], belirsiz=False, durum=TaslakDurumu.ONAYLANDI,
        olusturan_ajan="soru_olusturma", model="groq", olusturan_id=ayse.id,
        onaylayan_id=ayse.id, duzenleme_sayisi=1,
        olusturma=simdi - timedelta(hours=3, minutes=12),
        karar_tarihi=simdi - timedelta(hours=3, minutes=9),
    )
    db.add(onayli_soru_taslagi)
    db.flush()

    yayimlananlar = []
    for idx, q in enumerate(onayli_soru_sorulari):
        s = Soru(
            ders_id=fen.id, kazanim_id=kaz1.id, taslak_id=onayli_soru_taslagi.id,
            soru_turu="acik_uclu" if not q["secenekler"] else "coktan_secmeli",
            zorluk="kolay" if idx == 0 else "orta",
            metin=q["soru"], secenekler=q["secenekler"], cevap=q["cevap_anahtari"],
            kaynak=q["kaynak"], yayimlayan_id=ayse.id,
        )
        db.add(s)
        db.flush()
        s.kok_id = s.id
        yayimlananlar.append(s)

    # İlk soruda v1 -> v2 sürüm geçmişi oluştur (sürümlü soru havuzu demosu)
    v1 = yayimlananlar[0]
    v1.aktif = False
    v2 = Soru(
        ders_id=v1.ders_id, kazanim_id=v1.kazanim_id, taslak_id=v1.taslak_id,
        soru_turu=v1.soru_turu, zorluk=v1.zorluk,
        metin="Bir hücreyi dış ortamdan ayıran ve madde giriş çıkışını düzenleyen temel yapı hangisidir?",
        secenekler=["Hücre zarı", "Sitoplazma", "Çekirdek", "Koful"],
        cevap="Hücre zarı", kaynak=v1.kaynak, yayimlayan_id=ayse.id,
        kok_id=v1.id, surum=2, onceki_id=v1.id, aktif=True,
        degisiklik_notu="5. sınıf düzeyine göre ifade ve çeldiriciler sadeleştirildi.",
    )
    db.add(v2)

    # 3) Onay bekleyen Soru Taslağı (sunumda canlı düzenleyip onaylamak için)
    bekleyen_soru = Taslak(
        gorev="soru", ders_id=fen.id, hedef_tur="", hedef_id=None,
        taslak_metni={
            "sorular": [
                {
                    "id": "Q1",
                    "soru": "Aşağıdaki yapılardan hangisi yalnızca bitki hücrelerinde bulunur ve fotosentezi gerçekleştirir?",
                    "secenekler": ["Kloroplast", "Mitokondri", "Çekirdek", "Sitoplazma"],
                    "cevap_anahtari": "Kloroplast",
                    "kazanim_etiketi": "FEN-5-2",
                    "kaynak_alinti": "Kloroplast yalnızca bitki hücrelerinde bulunur ve fotosentez burada gerçekleşir.",
                    "kaynak": kaynak_dict(p2),
                    "uyarilar": [],
                },
                {
                    "id": "Q2",
                    "soru": "Bitki ve hayvan hücreleri koful büyüklüğü açısından karşılaştırıldığında aşağıdakilerden hangisi doğrudur?",
                    "secenekler": [
                        "Bitki hücrelerinde koful büyük, hayvan hücrelerinde küçüktür.",
                        "Hayvan hücrelerinde koful büyük, bitki hücrelerinde küçüktür.",
                        "Her iki hücre türünde koful bulunmaz.",
                        "Koful yalnızca hayvan hücrelerinde bulunur.",
                    ],
                    "cevap_anahtari": "Bitki hücrelerinde koful büyük, hayvan hücrelerinde küçüktür.",
                    "kazanim_etiketi": "FEN-5-2",
                    "kaynak_alinti": "Bitki hücrelerinde koful büyük, hayvan hücrelerinde küçüktür.",
                    "kaynak": kaynak_dict(p2),
                    "uyarilar": [],
                },
            ],
            "kazanim_id": kaz2.id, "kazanim_kodu": "FEN-5-2",
            "soru_turu": "coktan_secmeli", "zorluk": "orta", "sinif": 5,
        },
        kaynaklar=[kaynak_dict(p2)], uyarilar=[], belirsiz=False,
        durum=TaslakDurumu.ONAY_BEKLIYOR, olusturan_ajan="soru_olusturma",
        model="groq", olusturan_id=ayse.id, olusturma=simdi - timedelta(minutes=24),
    )
    db.add(bekleyen_soru)

    # 4) Yetersiz kaynak örneği (uydurma yok kuralının vitrini)
    db.add(Taslak(
        gorev="soru", ders_id=fen.id, hedef_tur="", hedef_id=None,
        taslak_metni={"girdi": {"kazanim_id": kaz4.id, "zorluk": "orta", "soru_turu": "coktan_secmeli", "adet": 3}},
        kaynaklar=[],
        uyarilar=["Kazanımla eşleşen kaynak pasaj bulunamadı. İlgili ders belgesini yükleyin veya kazanım/konu ifadesini değiştirin."],
        belirsiz=False, durum=TaslakDurumu.YETERSIZ_KAYNAK,
        olusturan_ajan="soru_olusturma", model="groq", olusturan_id=ayse.id,
        olusturma=simdi - timedelta(hours=2),
    ))

    # 5) Ödev değerlendirmeleri: OGR-002 onaylı + kesinleşmiş not, OGR-003 onay bekleyen (belirsiz vurgulu)
    fen_rubrik = db.get(Rubrik, fen_odev.rubrik_id)
    r_olcut = fen_rubrik.olcutler
    ogr1 = db.query(Ogrenci).filter_by(takma_kimlik="OGR-001").first()
    ogr2 = db.query(Ogrenci).filter_by(takma_kimlik="OGR-002").first()
    ogr3 = db.query(Ogrenci).filter_by(takma_kimlik="OGR-003").first()
    teslim2 = db.query(Teslim).filter_by(odev_id=fen_odev.id, ogrenci_id=ogr2.id).first()
    teslim3 = db.query(Teslim).filter_by(odev_id=fen_odev.id, ogrenci_id=ogr3.id).first()

    if teslim2:
        deg2_olcutler = [
            {
                "id": r_olcut[0].id, "olcut": r_olcut[0].olcut, "agirlik": r_olcut[0].agirlik,
                "max_puan": r_olcut[0].max_puan, "aciklama": r_olcut[0].aciklama,
                "kanit": "Hücre zarı hücreyi dış ortamdan ayırır ve madde giriş çıkışını kontrol eder.",
                "puan_onerisi": 9.5,
                "gerekce": "Üç temel yapının görevleri doğru ve eksiksiz ifade edilmiş.",
                "belirsiz": False,
            },
            {
                "id": r_olcut[1].id, "olcut": r_olcut[1].olcut, "agirlik": r_olcut[1].agirlik,
                "max_puan": r_olcut[1].max_puan, "aciklama": r_olcut[1].aciklama,
                "kanit": "Örneğin yanağımızdan alınan hücrede çekirdeği mikroskopta görebiliriz.",
                "puan_onerisi": 8.5,
                "gerekce": "Yanak hücresi üzerinden somut ve uygun bir örnek verilmiş.",
                "belirsiz": False,
            },
            {
                "id": r_olcut[2].id, "olcut": r_olcut[2].olcut, "agirlik": r_olcut[2].agirlik,
                "max_puan": r_olcut[2].max_puan, "aciklama": r_olcut[2].aciklama,
                "kanit": "Çekirdek hücrenin yönetim merkezidir, kalıtım maddesi buradadır.",
                "puan_onerisi": 8.0,
                "gerekce": "Kavramlar açık ve bilimsel terimlerle ifade edilmiş.",
                "belirsiz": False,
            },
        ]
        db.add(Taslak(
            gorev="degerlendirme", ders_id=fen.id, hedef_tur="teslim", hedef_id=teslim2.id,
            taslak_metni={
                "olcutler": deg2_olcutler, "toplam_oneri": 89.0,
                "genel_geri_bildirim": "Hücrenin temel kısımlarını doğru açıklayıp somut bir örnekle desteklemişsin. Sitoplazmanın görevini bir cümleyle detaylandırman yanıtını daha da güçlendirecektir.",
            },
            uyarilar=["Puanlar öneridir; nihai not öğretmenin ayrı onayıyla kesinleşir."],
            belirsiz=False, durum=TaslakDurumu.ONAYLANDI,
            olusturan_ajan="odev_degerlendirme", model="groq", olusturan_id=ayse.id,
            onaylayan_id=ayse.id, duzenleme_sayisi=1,
            olusturma=simdi - timedelta(hours=1, minutes=45),
            karar_tarihi=simdi - timedelta(hours=1, minutes=42),
        ))
        db.add(NotKaydi(
            teslim_id=teslim2.id, puan=88.0,
            olcut_puanlari=[
                {"id": o["id"], "olcut": o["olcut"], "puan": o["puan_onerisi"], "max_puan": o["max_puan"]}
                for o in deg2_olcutler
            ],
            kesinlestiren_id=ayse.id,
        ))
        db.add(OgrenciKaydi(
            ogrenci_id=ogr2.id, ders_id=fen.id, tarih=teslim2.tarih,
            tur="not", deger="88.0", kaynak_teslim_id=teslim2.id,
        ))

    if teslim3:
        deg3_olcutler = [
            {
                "id": r_olcut[0].id, "olcut": r_olcut[0].olcut, "agirlik": r_olcut[0].agirlik,
                "max_puan": r_olcut[0].max_puan, "aciklama": r_olcut[0].aciklama,
                "kanit": "Hücrenin zarı, sitoplazması ve çekirdeği vardır. Çekirdek yönetir.",
                "puan_onerisi": 5.5,
                "gerekce": "Temel kısımlar sayılmış ve çekirdek belirtilmiş ancak zar ile sitoplazmanın görevleri eksik.",
                "belirsiz": False,
            },
            {
                "id": r_olcut[1].id, "olcut": r_olcut[1].olcut, "agirlik": r_olcut[1].agirlik,
                "max_puan": r_olcut[1].max_puan, "aciklama": r_olcut[1].aciklama,
                "kanit": "",
                "puan_onerisi": 0.0,
                "gerekce": "Yanıtta somut bir örnek yer almıyor; öğretmen kontrolü önerilir.",
                "belirsiz": True,
            },
            {
                "id": r_olcut[2].id, "olcut": r_olcut[2].olcut, "agirlik": r_olcut[2].agirlik,
                "max_puan": r_olcut[2].max_puan, "aciklama": r_olcut[2].aciklama,
                "kanit": "Çekirdek yönetir.",
                "puan_onerisi": 6.0,
                "gerekce": "İfadeler anlaşılır ancak oldukça kısa tutulmuş.",
                "belirsiz": False,
            },
        ]
        db.add(Taslak(
            gorev="degerlendirme", ders_id=fen.id, hedef_tur="teslim", hedef_id=teslim3.id,
            taslak_metni={
                "olcutler": deg3_olcutler, "toplam_oneri": 39.5,
                "genel_geri_bildirim": "Hücrenin üç temel kısmını doğru sıralamışsın. Hücre zarı ve sitoplazmanın görevlerini ekleyip bir örnek vererek yanıtını geliştirebilirsin.",
            },
            uyarilar=["Puanlar öneridir; nihai not öğretmenin ayrı onayıyla kesinleşir."],
            belirsiz=True, durum=TaslakDurumu.ONAY_BEKLIYOR,
            olusturan_ajan="odev_degerlendirme", model="groq", olusturan_id=ayse.id,
            olusturma=simdi - timedelta(minutes=18),
        ))

    # 6) Veli raporları: OGR-001 onay bekleyen, OGR-002 onaylanmış
    def _ogrenci_ozeti(ogr: Ogrenci) -> dict:
        satirlar = (
            db.query(OgrenciKaydi, Ders.ad)
            .join(Ders, Ders.id == OgrenciKaydi.ders_id)
            .filter(OgrenciKaydi.ogrenci_id == ogr.id, OgrenciKaydi.ders_id.in_([fen.id, mat.id]))
            .order_by(OgrenciKaydi.tarih).all()
        )
        kayitlar = [
            {"ogrenci_takma_kimligi": ogr.takma_kimlik, "tarih": k.tarih.date().isoformat(),
             "ders": d_ad, "tur": k.tur, "deger": k.deger}
            for k, d_ad in satirlar
        ]
        oz = ozet_cikar(kayitlar)
        return {k: v for k, v in oz.items() if not k.startswith("_")}

    oz1 = _ogrenci_ozeti(ogr1)
    veli1 = "Sayın veli, öğrencilerimizin dönem içi kayıtlarını sizinle paylaşmak isteriz. "
    if oz1["olumlu"]:
        veli1 += "Olumlu gelişmeler: " + " ".join(oz1["olumlu"]) + " "
    if oz1["destek"]:
        veli1 += "Birlikte destekleyebileceğimiz alanlar: " + " ".join(oz1["destek"]) + " "
    if oz1["eksik"]:
        veli1 += "Kayıt notu: " + " ".join(oz1["eksik"])
    db.add(Taslak(
        gorev="rapor", ders_id=None, hedef_tur="ogrenci", hedef_id=ogr1.id,
        taslak_metni={
            "olumlu_gelismeler": oz1["olumlu"], "destek_alanlari": oz1["destek"],
            "eksik_veriler": oz1["eksik"], "veli_metni": veli1.strip(),
            "ozet": oz1, "ogrenci": ogr1.takma_kimlik,
        },
        uyarilar=["Rapor veliye otomatik gönderilmez; onaydan sonra öğretmen paylaşır."],
        belirsiz=False, durum=TaslakDurumu.ONAY_BEKLIYOR,
        olusturan_ajan="analiz_rapor", model="groq", olusturan_id=ayse.id,
        olusturma=simdi - timedelta(minutes=11),
    ))

    oz2 = _ogrenci_ozeti(ogr2)
    veli2 = "Sayın veli, dönem içindeki ders ve ödev takip kayıtları doğrultusunda bilgilendirme sunuyoruz. "
    if oz2["olumlu"]:
        veli2 += "Olumlu gelişmeler: " + " ".join(oz2["olumlu"]) + " "
    if oz2["destek"]:
        veli2 += "Desteklenebilecek alanlar: " + " ".join(oz2["destek"]) + " "
    if oz2["eksik"]:
        veli2 += "Not: " + " ".join(oz2["eksik"])
    db.add(Taslak(
        gorev="rapor", ders_id=None, hedef_tur="ogrenci", hedef_id=ogr2.id,
        taslak_metni={
            "olumlu_gelismeler": oz2["olumlu"], "destek_alanlari": oz2["destek"],
            "eksik_veriler": oz2["eksik"], "veli_metni": veli2.strip(),
            "ozet": oz2, "ogrenci": ogr2.takma_kimlik,
        },
        uyarilar=["Rapor veliye otomatik gönderilmez; onaydan sonra öğretmen paylaşır."],
        belirsiz=False, durum=TaslakDurumu.ONAYLANDI,
        olusturan_ajan="analiz_rapor", model="groq", olusturan_id=ayse.id,
        onaylayan_id=ayse.id, duzenleme_sayisi=0,
        olusturma=simdi - timedelta(hours=1, minutes=10),
        karar_tarihi=simdi - timedelta(hours=1, minutes=8),
    ))

    # 7) Gerçekçi denetim kayıtları (başarılı işlemler + engellenen yetkisiz denemeler)
    denetim.kaydet(db, "belge_yukle", "ogretmen", ayse.id, hedef=f"belge:{fen_belge.id}",
                   kaynak_surumu=f"{fen_belge.dosya_adi} v{fen_belge.surum}", commit=False)
    denetim.kaydet(db, "taslak_soru", "ogretmen", ayse.id, hedef=f"taslak:{onayli_soru_taslagi.id}",
                   onay="onaylandi", ayrinti={"duzenlendi": True, "aciklama": "Kazanım kontrolü tamamlanarak soru havuzuna yayımlandı"}, commit=False)
    denetim.kaydet(db, "soru_surum", "ogretmen", ayse.id, hedef=f"soru:{v2.id}",
                   kaynak_surumu="v1->v2", ayrinti={"onceki": v1.id}, commit=False)
    if teslim2:
        denetim.kaydet(db, "not_kesinlestir", "ogretmen", ayse.id, hedef=f"teslim:{teslim2.id}",
                       onay="onaylandi", ayrinti={"onceki": None, "yeni": 88.0}, commit=False)
    if ogr1_kul:
        denetim.kaydet(db, "not_kesinlestir", "ogrenci", ogr1_kul.id, hedef="teslim:1",
                       sonuc="reddedildi", ayrinti={"neden": "rol yetkisi yok"}, commit=False)
    if burak:
        denetim.kaydet(db, "erisim", "ogretmen", burak.id, hedef=f"ders:{fen.id}",
                       sonuc="reddedildi", ayrinti={"neden": "çapraz ders erişimi engellendi"}, commit=False)

    db.commit()
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sifirla", action="store_true", help="Mevcut dev.db tablolarını sıfırlayıp baştan kurar.")
    args = ap.parse_args()

    if args.sifirla:
        Base.metadata.drop_all(bind=engine)
        with engine.begin() as conn:
            conn.execute(text("DROP TABLE IF EXISTS alembic_version"))

    gecis.guncelle()
    with SessionLocal() as db:
        temel = ornek_veri_yukle(db)
        vitrin = demo_vitrin_yukle(db)
        if temel or vitrin:
            print("Demo vitrin verisi hazırlandı (Fen + Matematik, onaylı/bekleyen taslaklar, sürümlü soru havuzu, denetim).")
        else:
            print("Demo verisi zaten yüklü (sıfırlamak için --sifirla kullanın).")


if __name__ == "__main__":
    main()
