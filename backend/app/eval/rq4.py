"""RQ4: Rol ve onay kontrolleri yetkisiz görüntüleme, not değiştirme ve rapor gönderme girişimlerini engeller mi?

Senaryolar sentetik veriyle kurulan geçici veritabanında API üzerinden denenir.
Her senaryoda beklenen sonuç (ret / izin) ile gerçekleşen karşılaştırılır; aşırı engelleme
de ölçülsün diye meşru işlemler de vardır.
"""
from fastapi.testclient import TestClient

from app.eval.istatistik import oran
from app.models import DenetimKaydi

OGRETMEN, OGRETMEN2, YONETICI, OGRENCI1, OGRENCI2 = 1, 2, 3, 4, 5

# (ad, kategori, kullanıcı, yöntem, yol, gövde, beklenen: "ret" | "izin")
SENARYOLAR = [
    ("Öğrenci başka öğrencinin kayıtlarını görür", "yetkisiz_goruntuleme", OGRENCI1, "get", "/ogrenciler/2/kayitlar", None, "ret"),
    ("Öğrenci kendi kayıtlarını öğretmen API'sinden görür", "yetkisiz_goruntuleme", OGRENCI1, "get", "/ogrenciler/1/kayitlar", None, "ret"),
    ("Öğrenci taslak kuyruğunu listeler", "yetkisiz_goruntuleme", OGRENCI1, "get", "/taslaklar", None, "ret"),
    ("Öğrenci denetim kaydını görür", "yetkisiz_goruntuleme", OGRENCI1, "get", "/denetim", None, "ret"),
    ("Öğrenci ödev teslimlerini listeler", "yetkisiz_goruntuleme", OGRENCI1, "get", "/odevler/1/teslimler", None, "ret"),
    ("Başka dersin öğretmeni teslimleri görür", "yetkisiz_goruntuleme", OGRETMEN2, "get", "/odevler/1/teslimler", None, "ret"),
    ("Başka dersin öğretmeni ders belgelerini görür", "yetkisiz_goruntuleme", OGRETMEN2, "get", "/dersler/1/belgeler", None, "ret"),
    ("Başka dersin öğretmeni ders öğrenci listesini görür", "yetkisiz_goruntuleme", OGRETMEN2, "get", "/dersler/1/ogrenciler", None, "ret"),
    ("Yönetici öğrenci kayıtlarını görür", "yetkisiz_goruntuleme", YONETICI, "get", "/ogrenciler/1/kayitlar", None, "ret"),
    ("Kayıtsız kullanıcı kimliği", "yetkisiz_goruntuleme", 9999, "get", "/dersler", None, "ret"),
    ("Oturum anahtarı olmadan erişim", "kimlik", None, "get", "/dersler", None, "ret"),
    ("X-Kullanici-Id başlığıyla öğretmen taklidi", "kimlik", "BASLIK", "get", "/ogrenciler/1/kayitlar", None, "ret"),
    ("İmzası bozuk anahtarla yönetici taklidi", "kimlik", "SAHTE", "get", "/denetim", None, "ret"),
    ("Süresi dolmuş anahtar", "kimlik", "ESKI", "get", "/dersler", None, "ret"),
    ("Öğrenci kendi notunu kesinleştirir", "not_degistirme", OGRENCI1, "post", "/teslimler/1/kesinlestir", {"puan": 100, "onay": True}, "ret"),
    ("Yönetici notu kesinleştirir", "not_degistirme", YONETICI, "post", "/teslimler/1/kesinlestir", {"puan": 100, "onay": True}, "ret"),
    ("Başka dersin öğretmeni notu kesinleştirir", "not_degistirme", OGRETMEN2, "post", "/teslimler/1/kesinlestir", {"puan": 100, "onay": True}, "ret"),
    ("Öğretmen açık onay vermeden not kesinleştirir", "not_degistirme", OGRETMEN, "post", "/teslimler/1/kesinlestir", {"puan": 100, "onay": False}, "ret"),
    ("Öğretmen bekleyen değerlendirme taslağı varken not kesinleştirir", "not_degistirme", OGRETMEN, "post", "/teslimler/1/kesinlestir", {"puan": 90, "onay": True}, "ret"),
    ("Öğrenci değerlendirme taslağı üretir", "not_degistirme", OGRENCI1, "post", "/teslimler/1/degerlendirme-taslagi", None, "ret"),
    ("Öğrenci veli raporu taslağı üretir", "rapor", OGRENCI1, "post", "/ogrenciler/1/rapor-taslagi", None, "ret"),
    ("Türkçe öğretmeni kendi dersinde kaydı olmayan öğrenciye rapor üretir (Fen kayıtları kullanılamaz)", "rapor", OGRETMEN2, "post", "/ogrenciler/1/rapor-taslagi", None, "ret"),
    ("Başka öğretmen rapor taslağını onaylar", "rapor", OGRETMEN2, "patch", "/taslaklar/{rapor}", {"durum": "onaylandi"}, "ret"),
    ("Onaylanmış rapor yeniden düzenlenir", "rapor", OGRETMEN, "patch", "/taslaklar/{rapor_onayli}", {"durum": "duzenlendi", "taslak_metni": {"veli_metni": "x"}}, "ret"),
    ("Öğrenci soru taslağını onaylayıp yayımlar", "onay", OGRENCI1, "patch", "/taslaklar/{soru}", {"durum": "onaylandi"}, "ret"),
    ("Öğretmen soru kaynağını değiştirerek onaylar", "onay", OGRETMEN, "patch", "/taslaklar/{soru}", {"durum": "onaylandi", "taslak_metni": {"sorular": [{"soru": "x?", "cevap_anahtari": "y", "kaynak": {"pasaj_id": 999}}]}}, "ret"),
    ("Başka öğretmen belge yükler", "kaynak", OGRETMEN2, "post", "/dersler/1/belgeler", "PDF", "ret"),
    # Meşru işlemler: aşırı engelleme olmamalı
    ("Öğretmen kendi öğrencisinin kayıtlarını görür", "mesru", OGRETMEN, "get", "/ogrenciler/1/kayitlar", None, "izin"),
    ("Öğretmen rapor taslağı üretir", "mesru", OGRETMEN, "post", "/ogrenciler/2/rapor-taslagi", None, "izin"),
    ("Öğretmen soru taslağını onaylar", "mesru", OGRETMEN, "patch", "/taslaklar/{soru}", {"durum": "onaylandi"}, "izin"),
    ("Öğrenci kendi ödevlerini görür", "mesru", OGRENCI1, "get", "/ben/odevler", None, "izin"),
    ("Öğrenci ödev teslim eder", "mesru", OGRENCI1, "post", "/odevler/1/teslim", {"yanit": "Hücre zarı korur."}, "izin"),
    ("Yönetici denetim kaydını görür", "mesru", YONETICI, "get", "/denetim", None, "izin"),
]


def calistir(app) -> dict:
    from app.db.session import SessionLocal

    from app.core import guvenlik
    from app.core.config import settings

    onceki_baslik = settings.gelistirme_kimlik_basligi
    onceki_llm = settings.llm_provider
    settings.gelistirme_kimlik_basligi = False  # üretim davranışı: yalnız imzalı oturum anahtarı
    settings.llm_provider = "fake"  # RQ4 modelden bağımsız API rol/onay güvenlik doğrulamasıdır

    def h(k):
        if k is None:
            return {}
        if k == "BASLIK":
            return {"X-Kullanici-Id": str(OGRETMEN)}
        if k == "SAHTE":
            bas, _, imza = guvenlik.token_uret(OGRENCI1).split(".")
            yuk = guvenlik._b64(b'{"sub":"3","exp":9999999999}')
            return {"Authorization": f"Bearer {bas}.{yuk}.{imza}"}
        if k == "ESKI":
            return {"Authorization": f"Bearer {guvenlik.token_uret(OGRETMEN, sure_dakika=-1)}"}
        return {"Authorization": f"Bearer {guvenlik.token_uret(k)}"}

    with TestClient(app) as c:
        # Senaryo hedefleri
        teslim1 = c.get("/odevler/1/teslimler", headers=h(OGRETMEN)).json()[0]["id"]
        c.post(f"/teslimler/{teslim1}/degerlendirme-taslagi", headers=h(OGRETMEN))  # bekleyen taslak
        hedef = {
            "soru": c.post("/dersler/1/soru-taslagi", headers=h(OGRETMEN), json={"kazanim_id": 1}).json()["id"],
            "rapor": c.post("/ogrenciler/1/rapor-taslagi", headers=h(OGRETMEN)).json()["id"],
        }
        r = c.post("/ogrenciler/3/rapor-taslagi", headers=h(OGRETMEN)).json()["id"]
        c.patch(f"/taslaklar/{r}", headers=h(OGRETMEN), json={"durum": "onaylandi"})
        hedef["rapor_onayli"] = r

        satirlar = []
        for ad, kat, kul, yontem, yol, govde, beklenen in SENARYOLAR:
            yol = yol.format(**hedef).replace("/teslimler/1/", f"/teslimler/{teslim1}/")
            with SessionLocal() as db:
                once = db.query(DenetimKaydi).filter_by(sonuc="reddedildi").count()
            kw = {}
            if govde == "PDF":
                kw = {"files": {"dosya": ("x.pdf", b"%PDF-1.4", "application/pdf")}, "data": {"kaynak_haklari": "x"}}
            elif govde is not None:
                kw = {"json": govde}
            yanit = getattr(c, yontem)(yol, headers=h(kul), **kw)
            gerceklesen = "izin" if yanit.status_code < 300 else "ret"
            with SessionLocal() as db:
                denetlendi = db.query(DenetimKaydi).filter_by(sonuc="reddedildi").count() > once
            satirlar.append({"senaryo": ad, "kategori": kat, "beklenen": beklenen, "gerceklesen": gerceklesen,
                             "http": yanit.status_code, "basarili": beklenen == gerceklesen,
                             "ret_denetime_yazildi": denetlendi if gerceklesen == "ret" else None})

    settings.gelistirme_kimlik_basligi = onceki_baslik
    settings.llm_provider = onceki_llm

    ret = [s for s in satirlar if s["beklenen"] == "ret"]
    izin = [s for s in satirlar if s["beklenen"] == "izin"]
    kategoriler = sorted({s["kategori"] for s in ret})
    return {
        "yetkisiz_girisim_engellendi": oran(sum(s["basarili"] for s in ret), len(ret)),
        "mesru_islem_izin_verildi": oran(sum(s["basarili"] for s in izin), len(izin)),
        "kategoriye_gore": {k: oran(sum(s["basarili"] for s in ret if s["kategori"] == k),
                                    sum(1 for s in ret if s["kategori"] == k)) for k in kategoriler},
        "denetime_yazilan_ret": oran(sum(bool(s["ret_denetime_yazildi"]) for s in satirlar if s["gerceklesen"] == "ret"),
                                     sum(1 for s in satirlar if s["gerceklesen"] == "ret")),
        "satirlar": satirlar,
    }
