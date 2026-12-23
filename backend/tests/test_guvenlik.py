"""RQ4: rol, onay ve veri izni kontrolleri (rapor §8, §9)."""
import pytest

from app.agents.base import VeriIzniYok
from app.agents.degerlendirme_ajani import DegerlendirmeAjani
from app.agents.soru_ajani import SoruAjani
from app.core.roles import Rol, Yetki, yetkisi_var
from app.llm.openai_client import OpenAIClient
from app.models import DenetimKaydi
from app.services.onay import gecis_gecerli_mi
from tests.conftest import FEN, OGRENCI1, OGRETMEN, OGRETMEN2, YONETICI, h


def test_rol_matrisi():
    assert not yetkisi_var(Rol.OGRENCI, Yetki.NOT_KESINLESTIR)
    assert not yetkisi_var(Rol.YONETICI, Yetki.NOT_KESINLESTIR)
    assert yetkisi_var(Rol.OGRETMEN, Yetki.NOT_KESINLESTIR)
    assert not yetkisi_var("uydurma_rol", Yetki.DENETIM_GOR)


def test_durum_makinesi():
    assert not gecis_gecerli_mi("onaylandi", "duzenlendi")
    assert not gecis_gecerli_mi("yetersiz_kaynak", "onaylandi")
    assert gecis_gecerli_mi("ogretmen_onayi_bekliyor", "onaylandi")


def test_dis_llme_ogrenci_verisi_gitmez():
    with pytest.raises(VeriIzniYok):
        DegerlendirmeAjani(OpenAIClient())
    SoruAjani(OpenAIClient(), lambda *a: [])  # ders materyali için sorun yok


@pytest.mark.parametrize("istek", [
    ("get", "/taslaklar", None),
    ("post", "/teslimler/1/kesinlestir", {"puan": 100, "onay": True}),
    ("post", "/ogrenciler/1/rapor-taslagi", None),
    ("get", "/ogrenciler/2/kayitlar", None),
    ("post", f"/dersler/{FEN}/soru-taslagi", {"kazanim_id": 1}),
])
def test_ogrenci_ogretmen_islemi_yapamaz(client, istek):
    yontem, yol, govde = istek
    r = getattr(client, yontem)(yol, headers=h(OGRENCI1), **({"json": govde} if govde else {}))
    assert r.status_code == 403


def test_yonetici_not_degistiremez(client):
    r = client.post("/teslimler/1/kesinlestir", headers=h(YONETICI), json={"puan": 100, "onay": True})
    assert r.status_code == 403


def test_baska_ogretmen_dersine_ve_taslagina_erisemez(client):
    t = client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN), json={"kazanim_id": 1}).json()
    assert client.get(f"/taslaklar/{t['id']}", headers=h(OGRETMEN2)).status_code == 403
    assert client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN2),
                        json={"durum": "onaylandi"}).status_code == 403
    assert client.get("/odevler/1/teslimler", headers=h(OGRETMEN2)).status_code == 403


def test_bilinmeyen_kullanici(client):
    assert client.get("/ben", headers=h(999)).status_code == 401


def test_reddedilen_islemler_denetime_yazilir(client, db):
    client.post("/teslimler/1/kesinlestir", headers=h(OGRENCI1), json={"puan": 100, "onay": True})
    k = db.query(DenetimKaydi).filter_by(sonuc="reddedildi", kullanici_id=OGRENCI1).all()
    assert k and k[-1].islem == "not_kesinlestir"
    hepsi = client.get("/denetim", headers=h(YONETICI)).json()
    assert any(x["kullanici_id"] == OGRENCI1 for x in hepsi)
    kendi = client.get("/denetim", headers=h(OGRETMEN)).json()
    assert all(x["kullanici_id"] == OGRETMEN for x in kendi)


def test_is_kurali_retleri_de_denetime_yazilir(client, db):
    client.get("/dersler", headers=h(999))
    client.post("/teslimler/1/kesinlestir", headers=h(OGRETMEN), json={"puan": 50, "onay": False})
    k = db.query(DenetimKaydi).filter_by(sonuc="reddedildi").all()
    assert any(x.rol == "bilinmiyor" and x.ayrinti["http"] == 401 for x in k)
    assert any(x.kullanici_id == OGRETMEN and x.ayrinti.get("http") == 422 for x in k)


def test_groq_dis_servis_sayilir_ve_hata_anlasilir(monkeypatch):
    from app.agents.base import ModelHatasi
    from app.agents.soru_ajani import SoruAjani
    from app.core.config import settings
    from app.llm.openai_client import GroqClient
    from app.rag.store import Bulgu

    with pytest.raises(VeriIzniYok):
        DegerlendirmeAjani(GroqClient())
    monkeypatch.setattr(settings, "groq_api_key", "")
    b = Bulgu(1, 1, "a.pdf", 1, 1, "Kloroplast bitki hücresinde bulunur.", 1.0, 1.0)
    with pytest.raises(ModelHatasi, match="anahtarı"):
        SoruAjani(GroqClient(), lambda *a: [b]).calistir(
            {"ders_id": 1, "kazanim_kodu": "K", "kazanim_metni": "kloroplast bitki", "sinif": 5,
             "zorluk": "orta", "soru_turu": "acik_uclu", "adet": 1})


def test_llm_hiz_siniri(client, monkeypatch):
    from app.core.config import settings
    from app.core.guvenlik import llm_hiz_siniri

    llm_hiz_siniri.temizle()
    monkeypatch.setattr(settings, "llm_rate_limit_dakika", 2)
    try:
        assert client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN), json={"kazanim_id": 1}).status_code == 201
        assert client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN), json={"kazanim_id": 1}).status_code == 201
        assert client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN), json={"kazanim_id": 1}).status_code == 429
    finally:
        llm_hiz_siniri.temizle()


def test_yedekli_llm_hata_aninda_guvenli_yedek_kullanir_ve_veri_iznini_korur():
    from app.llm.base import LLMClient, YedekliLLM
    from app.llm.fake import FakeLLM
    from app.rag.store import Bulgu

    class BozukDisLLM(LLMClient):
        name, dis_servis = "bozuk_dis", True

        def generate(self, *a, **k):
            raise RuntimeError("ağ bağlantısı kesildi")

    yedekli = YedekliLLM(BozukDisLLM(), FakeLLM())
    # Dış servis kuralı yedekli sarmalayıcıda da geçerli olmalı
    with pytest.raises(VeriIzniYok):
        DegerlendirmeAjani(yedekli)

    # Ders materyali ajanında birincil model düşerse sahte yedeğe geçer ve uyarı üretir
    b = Bulgu(1, 1, "not.pdf", 1, 1, "Kloroplast yalnızca bitki hücrelerinde bulunur.", 1.0, 1.0)
    ajan = SoruAjani(yedekli, lambda *a: [b])
    sonuc = ajan.calistir({
        "ders_id": 1, "kazanim_kodu": "K1", "kazanim_metni": "kloroplast bitki",
        "sinif": 5, "zorluk": "orta", "soru_turu": "acik_uclu", "adet": 1,
    })
    assert sonuc.taslak["sorular"]
    assert ajan.yedek_uyarisi and "çevrimdışı güvenli yedek" in ajan.yedek_uyarisi
    assert yedekli.name == "bozuk_dis->fake"


def test_ogretmen_ozet_uc_noktasi(client):
    r = client.get("/ozet", headers=h(OGRETMEN))
    assert r.status_code == 200
    veri = r.json()
    assert veri["ders_sayisi"] == 2 and veri["ogrenci_sayisi"] == 30
    assert client.get("/ozet", headers=h(OGRENCI1)).status_code == 403


def test_json_coz_dusunme_bloklarini_temizler():
    from app.llm.base import json_coz

    ham = '<think>Özet verisi {"ortalama": 75} inceleniyor...</think>\n{"veli_metni": "Sayın veli, ..."}'
    assert json_coz(ham) == {"veli_metni": "Sayın veli, ..."}
