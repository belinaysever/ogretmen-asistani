"""Aşama 3: soru ajanı ve onay → yayımlama akışı (rapor §5a)."""
import json

import pytest

from app.agents.base import CiktiGecersiz, YetersizKaynak
from app.agents.soru_ajani import SoruAjani
from app.llm.base import LLMClient
from app.rag.store import Bulgu
from tests.conftest import FEN, OGRETMEN, h

BULGU = Bulgu(7, 1, "not.pdf", 4, 2, "Kloroplast yalnızca bitki hücrelerinde bulunur.", 3.0, 1.0)
GIRDI = {"ders_id": 1, "kazanim_kodu": "K1", "kazanim_metni": "kloroplast bitki", "sinif": 5,
         "zorluk": "orta", "soru_turu": "acik_uclu", "adet": 2}


class SabitLLM(LLMClient):
    name, dis_servis = "sabit", False

    def __init__(self, cevap):
        self.cevap, self.cagri = cevap, 0

    def generate(self, *a, **k):
        self.cagri += 1
        return self.cevap if isinstance(self.cevap, str) else json.dumps(self.cevap)


def test_uydurma_kaynak_elenir():
    llm = SabitLLM({"sorular": [
        {"soru": "Kloroplast nerede bulunur?", "cevap_anahtari": "Bitki hücresi",
         "kaynak_pasaj": "P1", "kaynak_alinti": "Kloroplast yalnızca bitki hücrelerinde bulunur."},
        {"soru": "Uydurma soru nedir?", "cevap_anahtari": "x", "kaynak_pasaj": "P9"},
    ]})
    s = SoruAjani(llm, lambda *a: [BULGU]).calistir(GIRDI)
    assert len(s.taslak["sorular"]) == 1
    assert s.taslak["sorular"][0]["kaynak"] == {"pasaj_id": 7, "belge_id": 1, "dosya_adi": "not.pdf",
                                                "sayfa": 4, "surum": 2}
    assert any("P9" in u for u in s.uyarilar)


def test_alinti_kaynakta_yoksa_uyari():
    llm = SabitLLM({"sorular": [{"soru": "Kloroplast nerede?", "cevap_anahtari": "x",
                                 "kaynak_pasaj": "P1", "kaynak_alinti": "Mitokondri enerji üretir."}]})
    s = SoruAjani(llm, lambda *a: [BULGU]).calistir({**GIRDI, "adet": 1})
    assert s.belirsiz and s.taslak["sorular"][0]["uyarilar"]


def test_kaynak_yoksa_model_cagrilmaz():
    llm = SabitLLM("{}")
    with pytest.raises(YetersizKaynak):
        SoruAjani(llm, lambda *a: []).calistir(GIRDI)
    assert llm.cagri == 0


def test_gecersiz_json_sinirli_deneme():
    llm = SabitLLM("bu json değil")
    with pytest.raises(CiktiGecersiz):
        SoruAjani(llm, lambda *a: [BULGU]).calistir(GIRDI)
    assert llm.cagri == 2  # AGENT_MAX_JSON_DENEME; sonsuz döngü yok


def test_onaysiz_soru_havuza_girmez_onayla_girer(client):
    t = client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN),
                    json={"kazanim_id": 1, "adet": 2, "soru_turu": "coktan_secmeli"}).json()
    assert t["durum"] == "ogretmen_onayi_bekliyor"
    assert client.get(f"/dersler/{FEN}/sorular", headers=h(OGRETMEN)).json() == []

    # öğretmen ilk soruyu silip ikincisini düzenleyerek onaylar
    duzenli = t["taslak_metni"]["sorular"][1:]
    duzenli[0]["soru"] = "Düzenlenmiş soru metni?"
    r = client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
                     json={"durum": "onaylandi", "taslak_metni": {"sorular": duzenli}})
    assert r.status_code == 200 and r.json()["duzenleme_sayisi"] == 1
    havuz = client.get(f"/dersler/{FEN}/sorular", headers=h(OGRETMEN)).json()
    assert [s["metin"] for s in havuz] == ["Düzenlenmiş soru metni?"]
    assert havuz[0]["kaynak"]["sayfa"] >= 1

    # onaylanmış taslak tekrar değiştirilemez
    assert client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
                        json={"durum": "reddedildi"}).status_code == 409


def test_ogretmen_kaynagi_degistiremez(client):
    t = client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN),
                    json={"kazanim_id": 1, "adet": 1}).json()
    q = t["taslak_metni"]["sorular"]
    q[0]["kaynak"]["pasaj_id"] = 999
    r = client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
                     json={"durum": "duzenlendi", "taslak_metni": {"sorular": q}})
    assert r.status_code == 422


def test_kaynaksiz_kazanim_yetersiz_kaynak_kaydi(client):
    t = client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN), json={"kazanim_id": 4}).json()
    assert t["durum"] == "yetersiz_kaynak"


def test_duzenlemede_coktan_secmeli_cevap_seceneklerde_olmali(client):
    t = client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN),
                    json={"kazanim_id": 1, "adet": 1, "soru_turu": "coktan_secmeli"}).json()
    q = t["taslak_metni"]["sorular"]
    q[0]["cevap_anahtari"] = "Seceneklerde olmayan cevap"
    r = client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
                     json={"durum": "duzenlendi", "taslak_metni": {"sorular": q}})
    assert r.status_code == 422
