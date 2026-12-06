"""Sürümlü soru havuzu (rapor §10)."""
from tests.conftest import FEN, OGRETMEN, OGRETMEN2, h


def _yayimla(client):
    t = client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN),
                    json={"kazanim_id": 1, "adet": 1, "soru_turu": "coktan_secmeli"}).json()
    client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN), json={"durum": "onaylandi"})
    return client.get(f"/dersler/{FEN}/sorular", headers=h(OGRETMEN)).json()[0]


def test_duzenleme_yeni_surum_acar(client):
    s = _yayimla(client)
    assert s["surum"] == 1 and s["kok_id"] == s["id"]
    govde = {"metin": "Yeni metin nedir?", "secenekler": s["secenekler"], "cevap": s["cevap"],
             "degisiklik_notu": "dil düzeltmesi"}
    r = client.put(f"/sorular/{s['id']}", headers=h(OGRETMEN), json=govde)
    assert r.status_code == 200
    yeni = r.json()
    assert yeni["surum"] == 2 and yeni["onceki_id"] == s["id"] and yeni["kaynak"] == s["kaynak"]
    aktifler = client.get(f"/dersler/{FEN}/sorular", headers=h(OGRETMEN)).json()
    assert [x["id"] for x in aktifler] == [yeni["id"]]
    surumler = client.get(f"/sorular/{yeni['id']}/surumler", headers=h(OGRETMEN)).json()
    assert [x["surum"] for x in surumler] == [1, 2]
    # eski sürüm artık düzenlenemez
    assert client.put(f"/sorular/{s['id']}", headers=h(OGRETMEN), json=govde).status_code == 409


def test_cevap_seceneklerde_olmali_ve_yetki(client):
    s = _yayimla(client)
    govde = {"metin": "Metin nedir?", "secenekler": ["a", "b"], "cevap": "c"}
    assert client.put(f"/sorular/{s['id']}", headers=h(OGRETMEN), json=govde).status_code == 422
    govde["cevap"] = "a"
    assert client.put(f"/sorular/{s['id']}", headers=h(OGRETMEN2), json=govde).status_code == 403


def test_arsivleme(client):
    s = _yayimla(client)
    assert client.delete(f"/sorular/{s['id']}", headers=h(OGRETMEN)).status_code == 204
    assert client.get(f"/dersler/{FEN}/sorular", headers=h(OGRETMEN)).json() == []
    assert len(client.get(f"/dersler/{FEN}/sorular?arsiv=true", headers=h(OGRETMEN)).json()) == 1
