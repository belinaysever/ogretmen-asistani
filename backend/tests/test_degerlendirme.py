"""Aşama 4: rubrik ajanı; nihai not öğretmen onayından ayrı (rapor §5b)."""
import json

from app.agents.degerlendirme_ajani import DegerlendirmeAjani, agirlikli_toplam
from app.llm.base import LLMClient
from app.models import NotKaydi
from tests.conftest import OGRENCI1, OGRENCI2, OGRETMEN, h

RUBRIK = [
    {"id": 1, "olcut": "Doğruluk", "agirlik": 0.6, "max_puan": 10, "aciklama": ""},
    {"id": 2, "olcut": "Örnek", "agirlik": 0.4, "max_puan": 5, "aciklama": ""},
]


class SabitLLM(LLMClient):
    name, dis_servis = "sabit", False

    def __init__(self, cevap):
        self.cevap = cevap

    def generate(self, *a, **k):
        return json.dumps(self.cevap)


def test_eksik_olcut_aralik_disi_puan_ve_sahte_kanit():
    llm = SabitLLM({"olcutler": [
        {"olcut": "doğruluk", "kanit": "uydurulmuş alıntı", "puan_onerisi": 14, "gerekce": "iyi"},
        {"olcut": "Rubrikte olmayan", "puan_onerisi": 3},
    ], "genel_geri_bildirim": "Aferin"})
    s = DegerlendirmeAjani(llm).calistir({"yanit": "Hücre zarı korur.", "odev_basligi": "x",
                                          "olcutler": RUBRIK})
    d, o = s.taslak["olcutler"]
    assert d["puan_onerisi"] == 10 and d["belirsiz"]           # sınıra çekildi, kanıt yok
    assert o["puan_onerisi"] is None and o["belirsiz"]         # değerlendirilmeyen ölçüt
    assert len(s.uyarilar) >= 4 and s.belirsiz


def test_agirlikli_toplam():
    assert agirlikli_toplam([{**RUBRIK[0], "puan_onerisi": 10}, {**RUBRIK[1], "puan_onerisi": 2.5}]) == 80.0


def _teslim(client, ogrenci="OGR-002"):
    teslimler = client.get("/odevler/1/teslimler", headers=h(OGRETMEN)).json()
    return next(t for t in teslimler if t["ogrenci"] == ogrenci)


def test_degerlendirme_akisi_ve_not_kesinlestirme(client, db):
    teslim = _teslim(client)
    t = client.post(f"/teslimler/{teslim['id']}/degerlendirme-taslagi", headers=h(OGRETMEN)).json()
    assert t["durum"] == "ogretmen_onayi_bekliyor" and len(t["taslak_metni"]["olcutler"]) == 3
    assert db.query(NotKaydi).count() == 0  # taslak not oluşturmaz

    kes = lambda **k: client.post(f"/teslimler/{teslim['id']}/kesinlestir", headers=h(OGRETMEN),  # noqa
                                  json={"puan": 80, "onay": True, **k})
    assert kes().status_code == 409                 # taslak kararı verilmeden olmaz
    olcutler = t["taslak_metni"]["olcutler"]
    olcutler[0]["puan_onerisi"] = 9
    r = client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
                     json={"durum": "onaylandi", "taslak_metni": {"olcutler": olcutler}})
    assert r.status_code == 200
    assert kes(onay=False).status_code == 422       # açık onay şart
    assert kes().status_code == 200
    assert db.query(NotKaydi).one().puan == 80


def test_puan_duzenlemesi_rubrik_sinirinda(client):
    teslim = _teslim(client)
    t = client.post(f"/teslimler/{teslim['id']}/degerlendirme-taslagi", headers=h(OGRETMEN)).json()
    olcutler = t["taslak_metni"]["olcutler"]
    olcutler[0]["puan_onerisi"] = 99
    r = client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
                     json={"durum": "duzenlendi", "taslak_metni": {"olcutler": olcutler}})
    assert r.status_code == 422


def test_ogrenci_teslim_eder_geri_bildirimi_onaydan_sonra_gorur(client):
    assert client.post("/odevler/1/teslim", headers=h(OGRENCI1),
                       json={"yanit": "Hücre zarı hücreyi korur. Çekirdek yönetir."}).status_code == 201
    teslim = _teslim(client, "OGR-001")
    t = client.post(f"/teslimler/{teslim['id']}/degerlendirme-taslagi", headers=h(OGRETMEN)).json()
    gor = lambda: client.get("/ben/odevler", headers=h(OGRENCI1)).json()[0]  # noqa: E731
    assert gor()["geri_bildirim"] is None
    client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN), json={"durum": "onaylandi"})
    assert gor()["geri_bildirim"]["genel"]
    # öğrenci başka öğrencinin bilgisini görmez
    diger = client.get("/ben/odevler", headers=h(OGRENCI2)).json()[0]
    assert diger["teslim"]["id"] != teslim["id"] and diger["geri_bildirim"] is None


def test_not_guncellemesi_ogrenci_kaydini_da_gunceller(client, db):
    from app.models import OgrenciKaydi

    teslim = _teslim(client)
    assert client.post(f"/teslimler/{teslim['id']}/kesinlestir", headers=h(OGRETMEN),
                       json={"puan": 70, "onay": True}).status_code == 200
    assert client.post(f"/teslimler/{teslim['id']}/kesinlestir", headers=h(OGRETMEN),
                       json={"puan": 92, "onay": True}).status_code == 200
    kayitlar = db.query(OgrenciKaydi).filter_by(kaynak_teslim_id=teslim["id"], tur="not").all()
    assert len(kayitlar) == 1 and kayitlar[0].deger == "92.0"


def test_teslim_zamanlama_ve_yanit_guncelleme_uyarisi(client, db):
    from datetime import datetime, timedelta, timezone
    from app.models import Odev, OgrenciKaydi, Taslak

    # Geçmiş son teslim tarihi ile geç teslim testi
    odev = db.get(Odev, 1)
    odev.son_teslim_tarihi = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=2)
    db.commit()

    r = client.post("/odevler/1/teslim", headers=h(OGRENCI1), json={"yanit": "İlk yanıt metni."})
    assert r.status_code == 201
    tid = r.json()["id"]
    tk = db.query(OgrenciKaydi).filter_by(kaynak_teslim_id=tid, tur="teslim").one()
    assert tk.deger == "gec"

    taslak = client.post(f"/teslimler/{tid}/degerlendirme-taslagi", headers=h(OGRETMEN)).json()
    # Öğrenci teslim yanıtını güncellerse mevcut taslak belirsiz ve uyarılı işaretlenir
    assert client.post("/odevler/1/teslim", headers=h(OGRENCI1),
                       json={"yanit": "Güncellenmiş farklı yanıt metni."}).status_code == 201
    guncel = db.get(Taslak, taslak["id"])
    assert guncel.belirsiz and any("güncelledi" in u for u in guncel.uyarilar)


def test_toplu_degerlendirme_taslagi_ve_yetki(client, db):
    from app.models import Teslim
    from tests.conftest import OGRETMEN2

    # Yetkisiz kullanıcılar (öğrenci ve başka dersin öğretmeni) toplu değerlendirme başlatamaz
    assert client.post("/odevler/1/toplu-degerlendirme-taslagi", headers=h(OGRENCI1)).status_code == 403
    assert client.post("/odevler/1/toplu-degerlendirme-taslagi", headers=h(OGRETMEN2)).status_code == 403

    beklenen_teslim = db.query(Teslim).filter_by(odev_id=1).count()
    assert beklenen_teslim >= 2

    r1 = client.post("/odevler/1/toplu-degerlendirme-taslagi", headers=h(OGRETMEN))
    assert r1.status_code == 200
    veri1 = r1.json()
    assert veri1["uretilen_sayisi"] == beklenen_teslim and veri1["atlanan_sayisi"] == 0
    assert len(veri1["taslak_idleri"]) == beklenen_teslim
    assert db.query(NotKaydi).count() == 0  # toplu taslak da notu kesinleştirmez

    # İkinci kez çağrıldığında bekleyen taslakları olanlar mükerrer üretilmez, atlanır
    r2 = client.post("/odevler/1/toplu-degerlendirme-taslagi", headers=h(OGRETMEN))
    assert r2.status_code == 200
    assert r2.json()["uretilen_sayisi"] == 0 and r2.json()["atlanan_sayisi"] == beklenen_teslim
