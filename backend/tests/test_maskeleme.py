"""Kişisel veri maskeleme ve gözlem girişi (rapor §9)."""
import json

from app.agents.rapor_ajani import RaporAjani
from app.llm.base import LLMClient
from app.services.maskeleme import maskele
from tests.conftest import FEN, OGRETMEN, OGRETMEN2, TURKCE, h


def test_desenler():
    m, t = maskele("Veli tel 0532 123 45 67, e-posta veli@ornek.com, TC 12345678901. OGR-007 ile, OGR-001 kendisi",
                   "OGR-001")
    assert "0532" not in m and "@" not in m and "12345678901" not in m and "OGR-007" not in m
    assert "OGR-001" in m
    assert sorted(set(t)) == ["eposta", "ogrenci_kimligi", "tc_kimlik", "telefon"]


def test_not_ve_tarihler_maskelenmez():
    m, t = maskele("2026-10-20 tarihinde 85 puan, 8 ödevin 6 tanesi")
    assert t == [] and "85" in m


class KayitciLLM(LLMClient):
    name, dis_servis = "kayitci", False

    def __init__(self):
        self.prompt = ""

    def generate(self, system, prompt, json_mode=False, baglam=None):
        self.prompt = prompt
        return json.dumps({"veli_metni": "Metin"})


def test_rapor_modele_kisisel_veri_gondermez():
    llm = KayitciLLM()
    kayit = {"ogrenci_takma_kimligi": "OGR-001", "tarih": "2026-10-01", "ders": "Fen", "tur": "gozlem",
             "deger": "OGR-004 ile tartıştı, veli 05321234567 arandı"}
    s = RaporAjani(llm).calistir({"ogrenci_takma_kimligi": "OGR-001", "kayitlar": [kayit]})
    assert "OGR-004" not in llm.prompt and "05321234567" not in llm.prompt
    assert any("maskelendi" in u for u in s.uyarilar)


def test_gozlem_girisi(client):
    ok = client.post("/ogrenciler/1/gozlem", headers=h(OGRETMEN),
                     json={"ders_id": FEN, "metin": "Deneyde dikkatliydi."})
    assert ok.status_code == 201
    pii = client.post("/ogrenciler/1/gozlem", headers=h(OGRETMEN),
                      json={"ders_id": FEN, "metin": "Velisi 0532 123 45 67 numaradan arandı."})
    assert pii.status_code == 422 and "telefon" in pii.json()["detail"]
    # başka dersin öğretmeni bu derse gözlem ekleyemez; kendi dersine ekleyebilir
    assert client.post("/ogrenciler/1/gozlem", headers=h(OGRETMEN2),
                       json={"ders_id": FEN, "metin": "x x x"}).status_code == 403
    assert client.post("/ogrenciler/1/gozlem", headers=h(OGRETMEN2),
                       json={"ders_id": TURKCE, "metin": "Okuma hızı arttı."}).status_code == 201
