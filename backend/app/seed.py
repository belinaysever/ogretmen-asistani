"""Geliştirme ve test için SENTETİK örnek veri (rapor §6: gerçek öğrenci verisi kullanılmaz).

Ders metinleri proje ekibi tarafından yazılmış örnek metinlerdir.
"""
import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import (
    Ders, DersKaydi, Kazanim, Kullanici, Odev, Ogrenci, OgrenciKaydi, Rubrik, RubrikOlcutu, Teslim,
)
from app.core.guvenlik import sifre_hashle
from app.rag.ingest import dosya_ozeti
from app.services.belge_servisi import belge_ekle

FEN_NOTU = [
    # Sayfa 1
    "Hücre, canlıların yapısını oluşturan en küçük yapı birimidir. Bütün canlılar bir ya da daha "
    "fazla hücreden oluşur. Hücre zarı, hücreyi dış ortamdan ayırır ve madde alışverişini kontrol "
    "eder. Sitoplazma, hücre zarı ile çekirdek arasını dolduran sıvıdır ve organeller burada bulunur. "
    "Çekirdek, hücrenin yönetim merkezidir ve kalıtım maddesini taşır.",
    # Sayfa 2
    "Bitki hücrelerinde hücre zarının dışında hücre duvarı bulunur; hücre duvarı hücreye destek ve "
    "koruma sağlar. Hayvan hücrelerinde hücre duvarı yoktur. Kloroplast yalnızca bitki hücrelerinde "
    "bulunur ve fotosentez burada gerçekleşir. Mitokondri hem bitki hem hayvan hücrelerinde bulunur "
    "ve besinlerden enerji üretir. Bitki hücrelerinde koful büyük, hayvan hücrelerinde küçüktür.",
    # Sayfa 3
    "Hücreler çıplak gözle görülemeyecek kadar küçük olduğu için mikroskop ile incelenir. Mikroskopta "
    "preparat, tabla üzerine yerleştirilir. Önce küçük büyütmeli objektif kullanılır, görüntü kaba ve "
    "ince ayar vidalarıyla netleştirilir. Mikroskobun büyütmesi, oküler ile objektifin büyütme "
    "değerlerinin çarpımıyla bulunur.",
]

KAZANIMLAR = [
    ("FEN-5-1", "Hücrenin temel kısımlarını (hücre zarı, sitoplazma, çekirdek) ve görevlerini açıklar."),
    ("FEN-5-2", "Bitki ve hayvan hücrelerini hücre duvarı, kloroplast ve koful bakımından karşılaştırır."),
    ("FEN-5-3", "Mikroskobun kullanımını ve büyütmenin nasıl hesaplandığını açıklar."),
    ("FEN-5-4", "Güneş sistemindeki gezegenleri Güneş'e uzaklıklarına göre sıralar."),  # kaynak yok -> test
]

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

ORNEK_YANITLAR = [
    "Hücre zarı hücreyi dış ortamdan ayırır ve madde giriş çıkışını kontrol eder. Sitoplazmada "
    "organeller bulunur. Çekirdek hücrenin yönetim merkezidir, kalıtım maddesi buradadır. Örneğin "
    "yanağımızdan alınan hücrede çekirdeği mikroskopta görebiliriz.",
    "Hücrenin zarı, sitoplazması ve çekirdeği vardır. Çekirdek yönetir.",
    "Hücre zarı koruyucudur. Sitoplazma sıvıdır ve içinde mitokondri gibi organeller vardır. "
    "Çekirdek DNA'yı taşır ve hücrenin çalışmasını yönetir. Bitki hücresinde ayrıca hücre duvarı olur.",
    "Bilmiyorum.",
]

GOZLEMLER = [
    "Derse katılımı yüksek, sorular soruyor.",
    "Grup çalışmasında arkadaşlarına yardım etti.",
    "Deney sırasında güvenlik kurallarına uydu.",
    "Ödev açıklamalarını okumakta zorlanıyor, tekrar soruyor.",
    "Sözlü anlatımı gelişti.",
]


def sentetik_kayitlar(ogrenci_sayisi: int = 30, tohum: int = 42) -> list[dict]:
    """Her öğrenci için 8 haftalık not/teslim/gözlem kaydı (bazı öğrencilerde eğilim var)."""
    rnd = random.Random(tohum)
    kayitlar = []
    for i in range(1, ogrenci_sayisi + 1):
        kimlik = f"OGR-{i:03d}"
        temel = rnd.randint(45, 85)
        egilim = rnd.choice([-2, 0, 0, 1, 2])  # hafta başına puan değişimi
        for ders in ("Fen Bilimleri", "Matematik"):
            for hafta in range(8):
                tarih = (datetime(2026, 9, 15) + timedelta(weeks=hafta)).date().isoformat()
                if rnd.random() < 0.9:
                    puan = max(0, min(100, temel + egilim * hafta + rnd.randint(-6, 6)))
                    kayitlar.append({"ogrenci_takma_kimligi": kimlik, "tarih": tarih, "ders": ders,
                                     "tur": "not", "deger": str(puan)})
                if rnd.random() < 0.7:
                    gec = rnd.random() < (0.5 if egilim < 0 else 0.1)
                    kayitlar.append({"ogrenci_takma_kimligi": kimlik, "tarih": tarih, "ders": ders,
                                     "tur": "teslim", "deger": "gec" if gec else "zamaninda"})
            if rnd.random() < 0.6:
                kayitlar.append({"ogrenci_takma_kimligi": kimlik, "tarih": "2026-10-20", "ders": ders,
                                 "tur": "gozlem", "deger": rnd.choice(GOZLEMLER)})
    return kayitlar


# Yalnız geliştirme içindir; üretimde örnek veri yüklenmez (ORNEK_VERI yalnız development'ta çalışır).
DEMO_SIFRE = "demo1234"


def ornek_veri_yukle(db: Session, ogrenci_sayisi: int = 30) -> bool:
    if db.query(Kullanici).first():
        return False

    demo_hash = sifre_hashle(DEMO_SIFRE)  # tek seferlik hesap: PBKDF2 kasıtlı olarak yavaştır

    def kullanici(kadi: str, ad: str, rol: str) -> Kullanici:
        return Kullanici(kullanici_adi=kadi, sifre_hash=demo_hash, ad=ad, rol=rol)

    ogretmen = kullanici("ayse", "Öğretmen Ayşe (Fen + Matematik)", "ogretmen")
    ogretmen2 = kullanici("burak", "Öğretmen Burak (Türkçe)", "ogretmen")
    yonetici = kullanici("yonetici", "Okul Yöneticisi", "yonetici")
    db.add_all([ogretmen, ogretmen2, yonetici])
    db.flush()

    fen = Ders(ad="Fen Bilimleri", sinif=5, ogretmen_id=ogretmen.id)
    mat = Ders(ad="Matematik", sinif=5, ogretmen_id=ogretmen.id)
    tur = Ders(ad="Türkçe", sinif=5, ogretmen_id=ogretmen2.id)
    db.add_all([fen, mat, tur])
    db.flush()
    dersler = {"Fen Bilimleri": fen, "Matematik": mat}

    kazanimlar = [Kazanim(ders_id=fen.id, sinif=5, kod=k, kazanim_metni=m) for k, m in KAZANIMLAR]
    db.add_all(kazanimlar)

    rubrik = Rubrik(ad="Hücre açıklama rubriği", ders_id=fen.id, olcutler=[
        RubrikOlcutu(olcut="Kavram doğruluğu", agirlik=0.5, max_puan=10,
                     aciklama="Hücre zarı, sitoplazma ve çekirdeğin görevleri doğru açıklanmış."),
        RubrikOlcutu(olcut="Örnek kullanımı", agirlik=0.3, max_puan=10,
                     aciklama="Açıklama en az bir somut örnekle desteklenmiş."),
        RubrikOlcutu(olcut="Anlatım açıklığı", agirlik=0.2, max_puan=10,
                     aciklama="Cümleler açık, kavramlar doğru terimlerle ifade edilmiş."),
    ])
    db.add(rubrik)
    db.flush()
    odev = Odev(ders_id=fen.id, baslik="Hücrenin temel kısımları",
                aciklama="Hücrenin temel kısımlarını ve görevlerini örnek vererek açıklayınız.",
                kazanim_id=kazanimlar[0].id, rubrik_id=rubrik.id)
    db.add(odev)
    db.flush()

    ogrenciler = {}
    for i in range(1, ogrenci_sayisi + 1):
        kimlik = f"OGR-{i:03d}"
        kullanici_id = None
        if i <= 3:  # ilk üç öğrencinin portal hesabı var
            k = kullanici(f"ogr{i:03d}", f"Öğrenci {kimlik}", "ogrenci")
            db.add(k)
            db.flush()
            kullanici_id = k.id
        ogr = Ogrenci(takma_kimlik=kimlik, sinif=5, kullanici_id=kullanici_id)
        db.add(ogr)
        db.flush()
        ogrenciler[kimlik] = ogr
        db.add_all([DersKaydi(ogrenci_id=ogr.id, ders_id=d.id) for d in (fen, mat, tur)])

    for k in sentetik_kayitlar(ogrenci_sayisi):
        db.add(OgrenciKaydi(ogrenci_id=ogrenciler[k["ogrenci_takma_kimligi"]].id,
                            ders_id=dersler[k["ders"]].id,
                            tarih=datetime.fromisoformat(k["tarih"]), tur=k["tur"], deger=k["deger"]))

    # OGR-002..OGR-005 örnek teslim yaptı (OGR-001 kendi teslimini portaldan deneyebilir)
    for i, yanit in enumerate(ORNEK_YANITLAR, start=2):
        db.add(Teslim(odev_id=odev.id, ogrenci_id=ogrenciler[f"OGR-{i:03d}"].id, yanit=yanit))
    db.commit()

    belge_ekle(db, fen, "hucre_ders_notu.pdf", FEN_NOTU, dosya_ozeti("\n".join(FEN_NOTU).encode()),
               "5. Sınıf Fen Bilimleri Müfredat Ders Notu (Kurum İçi Materyal)", ogretmen.id)
    db.add_all([Kazanim(ders_id=mat.id, sinif=5, kod=k, kazanim_metni=m) for k, m in MAT_KAZANIMLAR])
    db.commit()
    belge_ekle(db, mat, "kesirler_ders_notu.pdf", MAT_NOTU, dosya_ozeti("\n".join(MAT_NOTU).encode()),
               "5. Sınıf Matematik Kesirler Ders Notu (Kurum İçi Materyal)", ogretmen.id)
    return True
