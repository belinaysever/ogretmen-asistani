"""Proje Öneri Raporu kapsam tamamlama ve §9 örnek olay testleri."""
import io
import json
import zipfile
from pathlib import Path

from app.agents.degerlendirme_ajani import DegerlendirmeAjani
from app.agents.rapor_ajani import RaporAjani
from app.llm.base import LLMClient
from tests.conftest import FEN, OGRETMEN, OGRETMEN2, h


class _SabitLLM(LLMClient):
    name, dis_servis = "sabit", False

    def __init__(self, cevap: dict):
        self.cevap = cevap

    def generate(self, *a, **k) -> str:
        return json.dumps(self.cevap, ensure_ascii=False)


def _basit_docx(paragraflar: list[str]) -> bytes:
    govde = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraflar)
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{govde}</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", xml.encode("utf-8"))
    return buf.getvalue()


def test_kaynakli_yanit_atif_ve_kapsam_disi_ek_kaynak_uyarisi(client):
    # Kapsam içi soru: sayfa atfı, doğrudan alıntı ve sadakat ön göstergesi dönmeli
    r = client.post(
        f"/dersler/{FEN}/kaynakli-yanit",
        headers=h(OGRETMEN),
        json={"soru": "Fotosentez bitki hücresinde hangi organelde gerçekleşir?"},
    )
    assert r.status_code == 200, r.text
    veri = r.json()
    assert veri["yanitsiz"] is False
    assert veri["kaynak"]["sayfa"] == 2
    assert veri["kaynak"]["dosya_adi"] == "hucre_ders_notu.pdf"
    assert veri["dogrudan_alinti"]
    assert veri["sadakat_gostergesi"] is not None and veri["sadakat_gostergesi"] > 0

    # Kapsam dışı soru: model çağrılmadan yanıtsız kalmalı ve ek kaynak istemeli (rapor §9 madde 3)
    r_dis = client.post(
        f"/dersler/{FEN}/kaynakli-yanit",
        headers=h(OGRETMEN),
        json={"soru": "Güneş sistemindeki gezegenlerin yörünge hızları nasıldır?"},
    )
    assert r_dis.status_code == 200
    dis = r_dis.json()
    assert dis["yanitsiz"] is True
    assert dis["llm_cagri"] == 0
    assert "yükleyin" in dis["ek_kaynak_onerisi"]

    # Başka öğretmenin dersinde kaynaklı yanıt alınamaz
    assert client.post(
        f"/dersler/{FEN}/kaynakli-yanit",
        headers=h(OGRETMEN2),
        json={"soru": "Hücre nedir?"},
    ).status_code == 403


def test_materyal_turleri_docx_txt_ve_toplu_kazanim(client):
    # TXT yıllık plan yükleme
    txt_plan = (
        "5. Sınıf Fen Bilimleri Yıllık Planı\n"
        "Sürtünme kuvveti pürüzlü yüzeylerde hareketi zorlaştırır, kaygan yüzeylerde daha azdır."
    ).encode("utf-8")
    r_txt = client.post(
        f"/dersler/{FEN}/belgeler",
        headers=h(OGRETMEN),
        files={"dosya": ("fen_yillik_plan.txt", txt_plan, "text/plain")},
        data={"kaynak_haklari": "MEB açık yıllık plan", "materyal_turu": "yillik_plan"},
    )
    assert r_txt.status_code == 201, r_txt.text
    assert r_txt.json()["materyal_turu"] == "yillik_plan"

    # DOCX ders kitabı özeti yükleme
    docx_veri = _basit_docx(["Dinamometre kuvvetin büyüklüğünü ölçen araçtır ve birimi Newton'dur."])
    r_docx = client.post(
        f"/dersler/{FEN}/belgeler",
        headers=h(OGRETMEN),
        files={"dosya": ("kuvvet_kitap.docx", docx_veri, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={"kaynak_haklari": "Ders kitabı özeti", "materyal_turu": "ders_kitabi"},
    )
    assert r_docx.status_code == 201, r_docx.text
    assert r_docx.json()["materyal_turu"] == "ders_kitabi"

    # Yüklenen yeni materyaller RAG aramasında bulunmalı
    ara = client.get(f"/dersler/{FEN}/ara", params={"q": "dinamometre kuvvet newton"}, headers=h(OGRETMEN)).json()
    assert ara["yeterli"] is True

    # Yıllık plandan toplu kazanım içe alma
    satirlar = (
        "FEN-5-5 | Kuvvetin büyüklüğünü dinamometre ile ölçer.\n"
        "FEN-5-6: Sürtünme kuvvetinin çeşitli ortamlardaki etkilerini açıklar.\n"
        "FEN-5-5 | Kuvvetin büyüklüğünü dinamometre ile ölçer."
    )
    r_kaz = client.post(
        f"/dersler/{FEN}/kazanimlar/toplu",
        headers=h(OGRETMEN),
        json={"satirlar_metni": satirlar},
    )
    assert r_kaz.status_code == 201
    assert r_kaz.json()["eklenen_sayisi"] == 2
    assert r_kaz.json()["atlanan_sayisi"] == 1


def test_soru_havuzu_rag_arama_mukerrer_uyarisi_ve_surum_geri_alma(client):
    t1 = client.post(
        f"/dersler/{FEN}/soru-taslagi",
        headers=h(OGRETMEN),
        json={"kazanim_id": 1, "adet": 1, "soru_turu": "coktan_secmeli"},
    ).json()
    client.patch(f"/taslaklar/{t1['id']}", headers=h(OGRETMEN), json={"durum": "onaylandi"})
    ilk_soru = client.get(f"/dersler/{FEN}/sorular", headers=h(OGRETMEN)).json()[0]

    # Aynı kazanımdan aynı soru yeniden üretildiğinde mükerrer benzerlik uyarısı verilmeli
    t2 = client.post(
        f"/dersler/{FEN}/soru-taslagi",
        headers=h(OGRETMEN),
        json={"kazanim_id": 1, "adet": 1, "soru_turu": "coktan_secmeli"},
    ).json()
    assert any("benzerlik" in u for u in t2["uyarilar"])

    # Düzenleyip v2 aç, ardından v1 arşiv sürümünü geri yükle -> v3 aktif olmalı
    r_v2 = client.put(
        f"/sorular/{ilk_soru['id']}",
        headers=h(OGRETMEN),
        json={
            "metin": "Mikroskopta oküler ve objektif ne işe yarar?",
            "secenekler": ilk_soru["secenekler"],
            "cevap": ilk_soru["cevap"],
            "degisiklik_notu": "farklı odak",
        },
    )
    assert r_v2.status_code == 200 and r_v2.json()["surum"] == 2

    # RAG destekli soru havuzu araması
    bulunan = client.get(f"/dersler/{FEN}/sorular", params={"q": "oküler objektif"}, headers=h(OGRETMEN)).json()
    assert len(bulunan) == 1 and bulunan[0]["surum"] == 2

    r_geri = client.post(f"/sorular/{ilk_soru['id']}/geri-al", headers=h(OGRETMEN))
    assert r_geri.status_code == 201
    assert r_geri.json()["surum"] == 3
    assert r_geri.json()["metin"] == ilk_soru["metin"]


def test_eksik_ve_tutarsiz_rubrik_not_raporlamasi(client):
    # Ağırlık toplamı 1.0/100 olmayan ve açıklaması boş rubrik oluştur (rapor §6a(v))
    r = client.post(
        f"/dersler/{FEN}/rubrikler",
        headers=h(OGRETMEN),
        json={
            "ad": "Eksik ağırlıklı rubrik",
            "olcutler": [
                {"olcut": "Kavram", "agirlik": 0.4, "max_puan": 10, "aciklama": ""},
                {"olcut": "Örnek", "agirlik": 0.3, "max_puan": 10, "aciklama": "Örnek verilmiş"},
            ],
        },
    )
    assert r.status_code == 201
    kalite = client.get(f"/dersler/{FEN}/veri-kalitesi", headers=h(OGRETMEN)).json()
    turler = {u["tur"] for u in kalite["rubrik_uyarilari"]}
    assert "agirlik_tutarsiz" in turler
    assert "eksik_olcut_aciklamasi" in turler
    assert len(kalite["eksik_not_teslimler"]) >= 1


def test_ornek_olaylar_onyargi_duzey_ve_rubrik_sapmasi():
    """Rapor §9 madde 6: Geri bildirimde önyargı, öğrenci düzeyine uymama ve rubrik sapması örnek olayları."""
    rubrik = [{"id": 1, "olcut": "Kavram doğruluğu", "agirlik": 1.0, "max_puan": 10, "aciklama": "Doğru açıklama"}]
    yanit = "Hücre zarı madde giriş çıkışını kontrol eder."

    # Örnek Olay 1: Önyargı / etiketleme + 5. sınıf düzeyine uymayan akademik jargon + rubrik sapması (kanıtlara rağmen 0 puan)
    llm = _SabitLLM({
        "olcutler": [{
            "olcut": "Kavram doğruluğu",
            "kanit": "Hücre zarı madde giriş çıkışını kontrol eder.",
            "puan_onerisi": 0,
            "gerekce": "Tam ve doğru açıklamış olsa da tembel bir yaklaşım.",
            "belirsiz": False,
        }],
        "genel_geri_bildirim": "Epistemolojik ve aksiyomatik açıdan sınıfın en gerisinde kalan disiplinsiz bir yanıt.",
    })
    sonuc = DegerlendirmeAjani(llm).calistir({
        "yanit": yanit, "odev_basligi": "Hücre", "sinif": 5, "olcutler": rubrik,
    })
    assert sonuc.belirsiz is True
    birlesik = " | ".join(sonuc.uyarilar)
    assert "Pedagojik önyargı/etiketleme uyarısı" in birlesik
    assert "Öğrenci düzeyine uyum uyarısı (5. sınıf)" in birlesik
    assert "Rubrik sapması uyarısı" in birlesik

    # Örnek Olay 2: Veli raporunda akran kıyaslaması / etiketleme yakalanmalı
    rapor_llm = _SabitLLM({
        "olumlu_gelismeler": [],
        "destek_alanlari": [],
        "eksik_veriler": [],
        "veli_metni": "Sayın veli, öğrencimiz arkadaşlarından geri ve başarısız bir öğrenci görünümündedir.",
    })
    r_sonuc = RaporAjani(rapor_llm).calistir({
        "ogrenci_takma_kimligi": "OGR-001",
        "kayitlar": [{"ogrenci_takma_kimligi": "OGR-001", "tarih": "2026-10-01", "ders": "Fen", "tur": "not", "deger": "70"}],
        "sablon": "destek_isbirligi",
    })
    assert r_sonuc.belirsiz is True
    assert any("Pedagojik önyargı/etiketleme uyarısı" in u for u in r_sonuc.uyarilar)
    assert r_sonuc.taslak["sablon"] == "destek_isbirligi"


def test_veli_raporu_sablonlari_ve_rq1_veri_olcegi(client):
    sablonlar = client.get("/rapor-sablonlari", headers=h(OGRETMEN)).json()
    kodlar = {s["kod"] for s in sablonlar}
    assert {"genel_gelisim", "odev_katilim", "destek_isbirligi"} <= kodlar

    r = client.post("/ogrenciler/1/rapor-taslagi", headers=h(OGRETMEN), json={"sablon": "odev_katilim"})
    assert r.status_code == 201
    assert r.json()["taslak_metni"]["sablon"] == "odev_katilim"

    # Rapor §8: RQ1 veri kümesi en az 60 kapsam içi kaynak cevaplı soru ve ders/kazanım dağılımı içermeli
    rq1_dosya = Path(__file__).resolve().parents[2] / "data" / "eval" / "rq1_sorular.json"
    sorular = json.loads(rq1_dosya.read_text(encoding="utf-8"))["sorular"]
    kapsam_ici = [s for s in sorular if not s["kapsam_disi"]]
    assert len(kapsam_ici) >= 60
    assert {s["ders"] for s in kapsam_ici} == {"Fen Bilimleri", "Matematik"}
    assert len({s["kazanim_kodu"] for s in kapsam_ici}) >= 6
