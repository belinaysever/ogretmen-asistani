"""RQ2: Öğretmen taslakları ne oranda kabul ediyor / düzeltiyor? Model puanı öğretmen puanından ne kadar sapıyor?
RQ3: Sistem destekli iş akışı süreyi azaltıyor mu? (öğretmen kronometre formu + sistemdeki karar süresi)
Ek: Soru kalitesi için iki değerlendirici arası uyum (kappa).
"""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

from sqlalchemy.orm import Session

from app.eval.istatistik import cohen_kappa, oran, ozet
from app.models import NotKaydi, Taslak, TaslakDurumu

KARARLI = (TaslakDurumu.ONAYLANDI, TaslakDurumu.REDDEDILDI)


def _csv(yol: Path) -> list[dict]:
    if not yol.exists():
        return []
    with yol.open(encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if any(v.strip() for v in r.values() if v)]


def rq2(db: Session) -> dict:
    taslaklar = db.query(Taslak).all()
    sonuc: dict = {"gorevler": {}}
    for gorev in ("soru", "degerlendirme", "rapor"):
        t = [x for x in taslaklar if x.gorev == gorev]
        karar = [x for x in t if x.durum in KARARLI]
        onay = [x for x in karar if x.durum == TaslakDurumu.ONAYLANDI]
        sonuc["gorevler"][gorev] = {
            "toplam": len(t),
            "yetersiz_kaynak": oran(sum(x.durum == TaslakDurumu.YETERSIZ_KAYNAK for x in t), len(t)),
            "karar_verilen": len(karar),
            "kabul": oran(len(onay), len(karar)),
            "duzenlemeden_kabul": oran(sum(x.duzenleme_sayisi == 0 for x in onay), len(karar)),
            "duzenleyerek_kabul": oran(sum(x.duzenleme_sayisi > 0 for x in onay), len(karar)),
            "red": oran(len(karar) - len(onay), len(karar)),
            "belirsiz_isaretli": oran(sum(x.belirsiz for x in t), len(t)),
        }

    # Soru taslakları: öğretmenin çıkardığı / metnini değiştirdiği soru oranı
    cikarilan = degisen = toplam = 0
    for x in taslaklar:
        if x.gorev != "soru" or x.durum != TaslakDurumu.ONAYLANDI or not x.ilk_taslak_metni:
            continue
        ilk = x.ilk_taslak_metni.get("sorular", [])
        kalan = list(x.taslak_metni.get("sorular", []))
        toplam += len(ilk)

        def _imza(q: dict):
            return (q["soru"], q["cevap_anahtari"], q.get("secenekler"))

        id_var = all(q.get("id") is not None for q in ilk) and all(s.get("id") is not None for s in kalan)
        if id_var:
            son_id = {s["id"]: s for s in kalan}
            for q in ilk:
                s = son_id.get(q["id"])
                if s is None:
                    cikarilan += 1
                elif _imza(s) != _imza(q):
                    degisen += 1
        else:
            # Eski taslaklar (id alanı yok): 1. geçiş birebir aynıları, 2. geçiş aynı pasajdan düzenlenenleri eşler
            bekleyen = []
            for q in ilk:
                q_pid = q["kaynak"]["pasaj_id"]
                esles = next((i for i, s in enumerate(kalan)
                              if s["kaynak"]["pasaj_id"] == q_pid and _imza(s) == _imza(q)), None)
                if esles is not None:
                    kalan.pop(esles)
                else:
                    bekleyen.append(q)
            for q in bekleyen:
                q_pid = q["kaynak"]["pasaj_id"]
                esles = next((i for i, s in enumerate(kalan) if s["kaynak"]["pasaj_id"] == q_pid), None)
                if esles is not None:
                    kalan.pop(esles)
                    degisen += 1
                else:
                    cikarilan += 1
    sonuc["soru_duzeyi"] = {"uretilen_onayli_taslaklarda": toplam,
                            "cikarilan": oran(cikarilan, toplam), "metni_degisen": oran(degisen, toplam)}

    # Değerlendirme: model ölçüt puanı vs öğretmenin onayladığı puan; model toplamı vs kesin not
    olcut_sapma, olcut_sapma_norm, toplam_sapma = [], [], []
    for x in taslaklar:
        if x.gorev != "degerlendirme" or x.durum != TaslakDurumu.ONAYLANDI or not x.ilk_taslak_metni:
            continue
        for ilk, son in zip(x.ilk_taslak_metni["olcutler"], x.taslak_metni["olcutler"]):
            if ilk["puan_onerisi"] is None or son["puan_onerisi"] is None:
                continue
            fark = abs(ilk["puan_onerisi"] - son["puan_onerisi"])
            olcut_sapma.append(fark)
            olcut_sapma_norm.append(fark / ilk["max_puan"] * 100)
        not_ = db.query(NotKaydi).filter_by(teslim_id=x.hedef_id).first()
        if not_:
            toplam_sapma.append(abs(x.ilk_taslak_metni["toplam_oneri"] - not_.puan))
    sonuc["puan_sapmasi"] = {
        "olcut_mutlak_sapma": ozet(olcut_sapma),
        "olcut_sapma_yuzde_max": ozet(olcut_sapma_norm),
        "toplam_vs_kesin_not": ozet(toplam_sapma),
    }
    return sonuc


def degerlendirici_uyumu(yol: Path) -> dict:
    satirlar = _csv(yol)
    if not satirlar:
        return {"durum": f"veri yok ({yol.name} boş)"}
    puan: dict = defaultdict(dict)
    for r in satirlar:
        puan[r["soru_id"]][r["degerlendirici"]] = r
    degerlendiriciler = sorted({r["degerlendirici"] for r in satirlar})
    if len(degerlendiriciler) != 2:
        return {"durum": f"tam iki değerlendirici gerekli, bulunan: {degerlendiriciler}"}
    a, b = degerlendiriciler
    ortak = [s for s in puan if a in puan[s] and b in puan[s]]
    sonuc = {"n_soru": len(ortak), "degerlendiriciler": [a, b]}
    for alan in ("kazanim_uyumu", "aciklik"):
        r1 = [int(puan[s][a][alan]) for s in ortak]
        r2 = [int(puan[s][b][alan]) for s in ortak]
        sonuc[alan] = {"ortalama": ozet([(x + y) / 2 for x, y in zip(r1, r2)]),
                       "agirlikli_kappa": round(cohen_kappa(r1, r2, "kuadratik"), 3)}
    d1 = [int(puan[s][a]["dogru_cevap"]) for s in ortak]
    d2 = [int(puan[s][b]["dogru_cevap"]) for s in ortak]
    sonuc["dogru_cevap"] = {"iki_degerlendirici_de_dogru": oran(sum(x and y for x, y in zip(d1, d2)), len(ortak)),
                            "kappa": round(cohen_kappa(d1, d2), 3)}
    return sonuc


def rq3(db: Session, is_yuku: Path) -> dict:
    sonuc: dict = {}
    sureler = defaultdict(list)
    for x in db.query(Taslak).filter(Taslak.karar_tarihi.isnot(None)):
        olusturma = x.olusturma.replace(tzinfo=None) if x.olusturma.tzinfo else x.olusturma
        karar = x.karar_tarihi.replace(tzinfo=None) if x.karar_tarihi.tzinfo else x.karar_tarihi
        sureler[x.gorev].append(max(0.0, (karar - olusturma).total_seconds() / 60))
    sonuc["taslak_uretimden_karara_dakika"] = {g: ozet(v) for g, v in sureler.items()}

    satirlar = _csv(is_yuku)
    if not satirlar:
        sonuc["is_yuku"] = {"durum": f"veri yok ({is_yuku.name} boş)"}
        return sonuc
    kosul = defaultdict(dict)
    for r in satirlar:
        kosul[r["gorev_id"]][r["kosul"]] = r
    ortak = [g for g in kosul if {"manuel", "sistem"} <= set(kosul[g])]
    manuel = [float(kosul[g]["manuel"]["dakika"]) for g in ortak]
    sistem = [float(kosul[g]["sistem"]["dakika"]) for g in ortak]
    farklar = [m - s for m, s in zip(manuel, sistem)]
    sonuc["is_yuku"] = {
        "n_gorev": len(ortak),
        "manuel_dakika": ozet(manuel), "sistem_dakika": ozet(sistem),
        "tasarruf_dakika": ozet(farklar),
        "tasarruf_yuzde": round(mean(farklar) / mean(manuel) * 100, 1) if manuel and mean(manuel) else None,
        "revizyon_sistem": ozet([float(kosul[g]["sistem"]["revizyon_sayisi"] or 0) for g in ortak]),
        "eslesmemis_gorevler": sorted(set(kosul) - set(ortak)),
    }
    return sonuc
