"""Aşama 2: kaynak yönetimi + RAG (rapor §6a, §9)."""
from app.models import Pasaj
from app.rag.ingest import pasajlara_bol
from app.rag.metin import tokenler
from tests.conftest import FEN, OGRETMEN, OGRETMEN2, basit_pdf, h


def test_turkce_normalizasyon():
    assert tokenler("HÜCRENİN Duvarı") == tokenler("hücrenin duvarı")
    assert tokenler("hücrenin")[0] == tokenler("hücre")[0]


def test_pasajlar_sayfa_numarasini_korur():
    p = pasajlara_bol(["Bir. Iki.", "", "Uc."])
    assert [x.sayfa for x in p] == [1, 3]


def test_arama_dogru_sayfayi_getirir(client):
    r = client.get(f"/dersler/{FEN}/ara", params={"q": "mikroskop büyütme oküler"}, headers=h(OGRETMEN))
    assert r.json()["yeterli"]
    assert r.json()["bulgular"][0]["sayfa"] == 3


def test_ilgisiz_sorgu_yetersiz(client):
    r = client.get(f"/dersler/{FEN}/ara", params={"q": "gezegenler güneş sistemi"}, headers=h(OGRETMEN))
    assert not r.json()["yeterli"]


def test_pdf_yukleme_surum_mukerrer_silme(client, db):
    pdf1 = basit_pdf(["Photosynthesis happens in chloroplast organelles.", ""])
    yukle = lambda veri: client.post(  # noqa: E731
        f"/dersler/{FEN}/belgeler", headers=h(OGRETMEN),
        files={"dosya": ("bitki.pdf", veri, "application/pdf")}, data={"kaynak_haklari": "Kendi notum"})

    r = yukle(pdf1)
    assert r.status_code == 201, r.text
    b1 = r.json()
    assert b1["surum"] == 1 and b1["metin_yok_sayfalar"] == [2]

    assert yukle(pdf1).status_code == 409  # aynı içerik tekrar yüklenemez

    r = yukle(basit_pdf(["Chloroplast contains chlorophyll pigment."]))
    b2 = r.json()
    assert b2["surum"] == 2
    bul = client.get(f"/dersler/{FEN}/ara", params={"q": "chloroplast"}, headers=h(OGRETMEN)).json()
    assert {x["belge_id"] for x in bul["bulgular"]} == {b2["id"]}  # eski sürüm aramada yok

    assert client.delete(f"/belgeler/{b2['id']}", headers=h(OGRETMEN)).status_code == 204
    assert db.query(Pasaj).filter_by(belge_id=b2["id"]).count() == 0


def test_pdf_disi_ve_haksiz_yukleme_reddedilir(client):
    r = client.post(f"/dersler/{FEN}/belgeler", headers=h(OGRETMEN),
                    files={"dosya": ("x.pdf", b"merhaba", "application/pdf")}, data={"kaynak_haklari": "x"})
    assert r.status_code == 415
    r = client.post(f"/dersler/{FEN}/belgeler", headers=h(OGRETMEN),
                    files={"dosya": ("x.pdf", basit_pdf(["a b c"]), "application/pdf")},
                    data={"kaynak_haklari": " "})
    assert r.status_code == 400


def test_baska_ogretmen_belge_yukleyemez(client):
    r = client.post(f"/dersler/{FEN}/belgeler", headers=h(OGRETMEN2),
                    files={"dosya": ("x.pdf", basit_pdf(["a"]), "application/pdf")},
                    data={"kaynak_haklari": "x"})
    assert r.status_code == 403


def test_turkce_pdf_metin_onarimi():
    from app.rag.ingest import turkce_metin_onar

    # Canva/Quartz '!' -> 'i' bozulması, ayrık aksanlar, ligatür ve CP1254 mojibake
    bozuk = "Sudak! sürtünme kuvvet!ne su d!renc! den!r. !ç!nde \ufb01z!k ve i\u0307şlem g\u0306 s\u0327."
    temiz = turkce_metin_onar(bozuk)
    assert "!" not in temiz
    assert "Sudaki sürtünme kuvvetine su direnci denir." in temiz
    assert "içinde fizik ve işlem ğ ş." in temiz
    assert turkce_metin_onar("Öðretmen þýk Ýstanbul") == "Öğretmen şık İstanbul"
