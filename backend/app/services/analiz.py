"""Öğrenci kayıtlarının deterministik özeti (rapor §5c).

Sayılar ve eğilimler burada hesaplanır; dil modeli yalnız bu özeti veli diline çevirir.
Böylece rapordaki her sayı kayıtlara kadar izlenebilir.
"""
from collections import defaultdict
from statistics import mean

ESIK_DEGISIM = 5  # puan
ESIK_DUSUK_ORTALAMA = 50
ESIK_GEC_TESLIM_ORANI = 0.3


def _sayi(deger: str) -> float | None:
    try:
        return float(deger)
    except (TypeError, ValueError):
        return None


def _yuvarla(x: float) -> float | int:
    x = round(x, 1)
    return int(x) if x == int(x) else x


def ozet_cikar(kayitlar: list[dict]) -> dict:
    """kayitlar: [{tarih (ISO), ders, tur: not|teslim|gozlem, deger}] — tek öğrenciye ait."""
    dersler: dict[str, dict] = defaultdict(lambda: {"notlar": [], "teslim": [], "gozlem": []})
    for k in sorted(kayitlar, key=lambda k: k["tarih"]):
        d = dersler[k["ders"]]
        if k["tur"] == "not":
            n = _sayi(k["deger"])
            if n is not None:
                d["notlar"].append(n)
        elif k["tur"] == "teslim":
            d["teslim"].append(k["deger"])
        elif k["tur"] == "gozlem":
            d["gozlem"].append(k["deger"])

    olumlu, destek, eksik = [], [], []
    ders_ozetleri = {}
    for ders, d in sorted(dersler.items()):
        notlar = d["notlar"]
        ozet = {"not_sayisi": len(notlar), "teslim_sayisi": len(d["teslim"]),
                "gozlemler": d["gozlem"]}
        if notlar:
            ozet["ortalama"] = _yuvarla(mean(notlar))
        if len(notlar) >= 4:
            yari = len(notlar) // 2
            ilk, son = _yuvarla(mean(notlar[:yari])), _yuvarla(mean(notlar[yari:]))
            ozet.update(ilk_donem_ortalama=ilk, son_donem_ortalama=son)
            if son - ilk >= ESIK_DEGISIM:
                olumlu.append(f"{ders} dersinde not ortalaması {ilk} puandan {son} puana yükseldi.")
            elif ilk - son >= ESIK_DEGISIM:
                destek.append(f"{ders} dersinde not ortalaması {ilk} puandan {son} puana düştü.")
        elif notlar:
            eksik.append(f"{ders} dersinde eğilim için yeterli not yok ({len(notlar)} not).")
        else:
            eksik.append(f"{ders} dersinde not kaydı yok.")

        if notlar and ozet["ortalama"] < ESIK_DUSUK_ORTALAMA:
            destek.append(f"{ders} dersinde not ortalaması {ozet['ortalama']}.")
        if d["teslim"]:
            gec = sum(1 for t in d["teslim"] if t == "gec")
            ozet["gec_teslim"] = gec
            if gec / len(d["teslim"]) > ESIK_GEC_TESLIM_ORANI:
                destek.append(f"{ders} dersinde {len(d['teslim'])} ödevin {gec} tanesi geç teslim edildi.")
            elif gec == 0 and len(d["teslim"]) >= 3:
                olumlu.append(f"{ders} dersinde {len(d['teslim'])} ödevin tamamı zamanında teslim edildi.")
        ders_ozetleri[ders] = ozet

    if not any(d["gozlem"] for d in dersler.values()):
        eksik.append("Öğretmen gözlem kaydı yok.")

    metinler = " ".join(olumlu + destek + eksik)
    return {
        "dersler": ders_ozetleri,
        "olumlu": olumlu,
        "destek": destek,
        "eksik": eksik,
        "kayit_sayisi": len(kayitlar),
        "_metin": metinler,
    }
