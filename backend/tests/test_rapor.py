"""Aşama 5: analiz & rapor ajanı (rapor §5c)."""
import json

import pytest

from app.agents.rapor_ajani import RaporAjani
from app.llm.base import LLMClient
from app.services.analiz import ozet_cikar
from tests.conftest import OGRETMEN, OGRETMEN2, h


def _k(tarih, deger, tur="not", ders="Fen", kimlik="OGR-1"):
    return {"ogrenci_takma_kimligi": kimlik, "tarih": tarih, "ders": ders, "tur": tur, "deger": deger}


def test_ozet_egilim_ve_eksik_veri():
    o = ozet_cikar([_k("2026-01-0" + str(i), str(v)) for i, v in enumerate([50, 52, 70, 72], 1)])
    assert o["dersler"]["Fen"]["ilk_donem_ortalama"] == 51
    assert any("yükseldi" in x for x in o["olumlu"])
    assert "Öğretmen gözlem kaydı yok." in o["eksik"]


class SabitLLM(LLMClient):
    name, dis_servis = "sabit", False

    def __init__(self, cevap):
        self.cevap = cevap

    def generate(self, *a, **k):
        return json.dumps(self.cevap)


def test_kayitlarda_olmayan_sayi_isaretlenir():
    kayitlar = [_k("2026-01-01", "60"), _k("2026-01-08", "64")]
    llm = SabitLLM({"veli_metni": "Ortalaması 62, sınıfın %90'ından iyi."})
    s = RaporAjani(llm).calistir({"ogrenci_takma_kimligi": "OGR-1", "kayitlar": kayitlar})
    assert s.belirsiz and "90" in s.uyarilar[0]


def test_capraz_ogrenci_engellenir():
    with pytest.raises(PermissionError):
        RaporAjani(SabitLLM({})).calistir(
            {"ogrenci_takma_kimligi": "OGR-1", "kayitlar": [_k("2026-01-01", "1", kimlik="OGR-2")]})


def test_rapor_akisi(client):
    t = client.post("/ogrenciler/1/rapor-taslagi", headers=h(OGRETMEN))
    assert t.status_code == 201, t.text
    t = t.json()
    assert t["taslak_metni"]["veli_metni"].startswith("Sayın veli")
    assert "Fen Bilimleri" in t["taslak_metni"]["ozet"]["dersler"]
    r = client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
                     json={"durum": "onaylandi", "taslak_metni": {"veli_metni": "Düzenlenmiş metin."}})
    assert r.json()["taslak_metni"]["veli_metni"] == "Düzenlenmiş metin."


def test_turkce_ogretmeni_fen_kayitlarini_goremez(client):
    # Öğretmen Burak'ın dersi Türkçe; öğrencinin yalnız Türkçe kayıtları ona açık (burada kayıt yok)
    r = client.get("/ogrenciler/1/kayitlar", headers=h(OGRETMEN2))
    assert r.status_code == 200 and r.json()["kayitlar"] == []


def test_kayit_yoksa_rapor_uretilmez(client):
    r = client.post("/ogrenciler/1/rapor-taslagi", headers=h(OGRETMEN2))
    assert r.status_code == 422


def test_rapor_duzenlemede_pii_engellenir_ve_sayi_uyarisi_guncellenir(client):
    t = client.post("/ogrenciler/1/rapor-taslagi", headers=h(OGRETMEN)).json()
    r_pii = client.patch(
        f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
        json={"durum": "duzenlendi", "taslak_metni": {"veli_metni": "Beni 0532 123 45 67 numarasından arayın."}},
    )
    assert r_pii.status_code == 422 and "telefon" in r_pii.json()["detail"]

    r_sayi = client.patch(
        f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
        json={"durum": "duzenlendi", "taslak_metni": {"veli_metni": "Sayın veli, öğrenci 999 puan aldı."}},
    )
    assert r_sayi.status_code == 200
    assert r_sayi.json()["belirsiz"] and any("999" in u for u in r_sayi.json()["uyarilar"])
