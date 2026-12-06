"""Aşama 6: ölçüm altyapısının kendisi doğru hesaplıyor mu?"""
import math

from app.eval.istatistik import cohen_kappa, wilson
from app.eval.yanitlayici import dogruluk, sadakat
from app.rag.metin import tokenler


def test_wilson():
    lo, hi = wilson(8, 10)
    assert 0.49 < lo < 0.50 and 0.94 < hi < 0.95
    assert math.isnan(wilson(0, 0)[0])


def test_kappa():
    assert cohen_kappa([1, 2, 3, 4], [1, 2, 3, 4]) == 1.0
    assert abs(cohen_kappa([1, 1, 0, 0], [1, 0, 1, 0])) < 1e-9
    # komşu puanlar kuadratik ağırlıkta tam uyumsuzluktan daha az cezalandırılır
    assert cohen_kappa([1, 2, 3, 4, 5], [2, 3, 4, 5, 5], "kuadratik") > cohen_kappa([1, 2, 3, 4, 5], [2, 3, 4, 5, 5])


def test_sadakat_ve_dogruluk():
    assert sadakat("Kloroplast bitki hücresinde bulunur", "Kloroplast yalnızca bitki hücrelerinde bulunur.") == 1.0
    assert sadakat("Gezegenler Güneş etrafında döner", "Kloroplast bitkide bulunur.") == 0.0
    assert dogruluk("Hücre duvarı destek ve koruma sağlar", ["destek", "koruma"]) == 1.0


def test_soru_kaliplari_eslesme_uretmez():
    assert tokenler("Depremler neden oluşur?") == ["depre"]


def test_rq2_ayni_pasajdan_coklu_soru_ve_rq3_utc_suresi(client, db):
    from pathlib import Path
    from app.eval.rq2_rq3 import rq2, rq3
    from tests.conftest import FEN, OGRETMEN, h

    # 3 soru üret (aynı pasajdan birden fazla soru gelebilir), 1'ini sil, 1'ini değiştir
    t = client.post(f"/dersler/{FEN}/soru-taslagi", headers=h(OGRETMEN),
                    json={"kazanim_id": 1, "adet": 3, "soru_turu": "acik_uclu"}).json()
    sorular = t["taslak_metni"]["sorular"]
    assert len(sorular) == 3
    duzenli = sorular[1:]
    duzenli[0]["soru"] = "Değiştirilmiş soru metni nedir?"
    r = client.patch(f"/taslaklar/{t['id']}", headers=h(OGRETMEN),
                     json={"durum": "onaylandi", "taslak_metni": {"sorular": duzenli}})
    assert r.status_code == 200

    sonuc_rq2 = rq2(db)
    assert sonuc_rq2["soru_duzeyi"]["uretilen_onayli_taslaklarda"] == 3
    assert sonuc_rq2["soru_duzeyi"]["cikarilan"]["k"] == 1
    assert sonuc_rq2["soru_duzeyi"]["metni_degisen"]["k"] == 1

    sonuc_rq3 = rq3(db, Path("olmayan.csv"))
    # UTC uyumu sayesinde karar süresi ~0 dakika olmalı (180 dakika sapma olmamalı)
    assert sonuc_rq3["taslak_uretimden_karara_dakika"]["soru"]["ortalama"] < 5.0
