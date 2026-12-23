"""RQ1: Kaynaklı RAG, belgesiz LLM yanıtına kıyasla doğru sayfa atfını ve kaynak sadakatini artırır mı?

Üç ölçüm katmanı:
1. Getirme (modelden bağımsız): hit@1, hit@3, MRR — arama doğru sayfayı buluyor mu?
2. Yanıt: doğru sayfa atfı, sadakat (otomatik gösterge), anahtar kavram doğruluğu — RAG vs belgesiz
3. Yanıtsız kalma: kapsam dışı sorularda doğru yanıtsız kalma, kapsam içinde yanlış yanıtsız kalma
"""
import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.eval.istatistik import eslestirilmis_fark, oran, ozet
from app.eval.yanitlayici import belgesiz_yanit, dogruluk, rag_yanit, sadakat
from app.models import Pasaj
from app.rag.store import depo


def _dengeli_alt_kume(sorular: list[dict], max_soru: int) -> list[dict]:
    """Ücretsiz API günlük kota sınırlarında (ör. Groq 100 RPD) kazanım dengesini koruyan alt örneklem seçer."""
    if max_soru <= 0 or len(sorular) <= max_soru:
        return sorular
    dis = [s for s in sorular if s.get("kapsam_disi")]
    ic = [s for s in sorular if not s.get("kapsam_disi")]
    hedef_dis = min(len(dis), max(2, max_soru // 4))
    hedef_ic = max(1, max_soru - hedef_dis)

    gruplar: dict[str, list[dict]] = {}
    for s in ic:
        gruplar.setdefault(s.get("kazanim_kodu", ""), []).append(s)
    secilen_ic: list[dict] = []
    tur = 0
    while len(secilen_ic) < hedef_ic:
        eklendi = False
        for g in gruplar.values():
            if tur < len(g) and len(secilen_ic) < hedef_ic:
                secilen_ic.append(g[tur])
                eklendi = True
        if not eklendi:
            break
        tur += 1
    return secilen_ic + dis[:hedef_dis]


def calistir(db: Session, llm, soru_dosyasi: Path, max_soru: int | None = None) -> dict:
    sorular = json.loads(soru_dosyasi.read_text(encoding="utf-8"))["sorular"]
    if max_soru:
        sorular = _dengeli_alt_kume(sorular, max_soru)
    vdepo = depo(db)
    ders_idleri = {s["ders_id"] for s in sorular}
    sayfa_metinleri: dict[int, dict[int, str]] = {d: {} for d in ders_idleri}
    for p in db.query(Pasaj).filter(Pasaj.ders_id.in_(ders_idleri)):
        sayfa_metinleri[p.ders_id][p.sayfa] = sayfa_metinleri[p.ders_id].get(p.sayfa, "") + " " + p.metin

    satirlar = []
    for s in sorular:
        bulgular = vdepo.ara(s["soru"], s["ders_id"], 5)
        sayfalar = [b.sayfa for b in bulgular]
        rag = rag_yanit(llm, vdepo.ara, s["ders_id"], s["soru"])
        bel = belgesiz_yanit(llm, s["soru"], sayfa_metinleri[s["ders_id"]])
        satir = {
            "id": s["id"], "soru": s["soru"], "kapsam_disi": s["kapsam_disi"],
            "ders": s.get("ders", f"Ders #{s['ders_id']}"),
            "kazanim_kodu": s.get("kazanim_kodu", "BELIRTILMEDI"),
            "beklenen_sayfa": s["beklenen_sayfa"], "getirilen_sayfalar": sayfalar,
        }
        if not s["kapsam_disi"]:
            beklenen = s["beklenen_sayfa"]
            sira = sayfalar.index(beklenen) + 1 if beklenen in sayfalar else None
            satir.update(hit1=sira == 1, hit3=bool(sira and sira <= 3), rr=1 / sira if sira else 0.0)
        for ad, y in (("rag", rag), ("belgesiz", bel)):
            satir[ad] = {
                "yanitsiz": y["yanitsiz"], "yanit": y["yanit"], "sayfa": y["sayfa"],
                "sayfa_dogru": (not y["yanitsiz"]) and y["sayfa"] == s["beklenen_sayfa"],
                "sadakat": sadakat(y["yanit"], y["pasaj_metni"]) if not y["yanitsiz"] else None,
                "dogruluk": dogruluk(y["yanit"], s["anahtarlar"]) if not s["kapsam_disi"] else None,
                "neden": y.get("neden", ""),
            }
        satirlar.append(satir)

    ic = [r for r in satirlar if not r["kapsam_disi"]]
    dis = [r for r in satirlar if r["kapsam_disi"]]
    ders_dagilimi: dict[str, int] = {}
    kazanim_dagilimi: dict[str, int] = {}
    for r in ic:
        ders_dagilimi[r["ders"]] = ders_dagilimi.get(r["ders"], 0) + 1
        kazanim_dagilimi[r["kazanim_kodu"]] = kazanim_dagilimi.get(r["kazanim_kodu"], 0) + 1

    sonuc = {
        "n_kapsam_ici": len(ic), "n_kapsam_disi": len(dis), "model": llm.name,
        "ders_dagilimi": ders_dagilimi,
        "kazanim_dagilimi": kazanim_dagilimi,
        "getirme": {
            "hit@1": oran(sum(r["hit1"] for r in ic), len(ic)),
            "hit@3": oran(sum(r["hit3"] for r in ic), len(ic)),
            "mrr": ozet([r["rr"] for r in ic]),
        },
        "kosullar": {},
        "satirlar": satirlar,
    }
    for ad in ("rag", "belgesiz"):
        cevaplanan = [r for r in ic if not r[ad]["yanitsiz"]]
        sonuc["kosullar"][ad] = {
            "dogru_sayfa_atfi": oran(sum(r[ad]["sayfa_dogru"] for r in ic), len(ic)),
            "sadakat_cevaplananlarda": ozet([r[ad]["sadakat"] for r in cevaplanan]),
            "anahtar_dogruluk": ozet([r[ad]["dogruluk"] for r in ic]),
            "kapsam_disi_dogru_yanitsiz": oran(sum(r[ad]["yanitsiz"] for r in dis), len(dis)),
            "kapsam_ici_yanlis_yanitsiz": oran(sum(r[ad]["yanitsiz"] for r in ic), len(ic)),
        }
    a = [float(r["rag"]["sayfa_dogru"]) for r in ic]
    b = [float(r["belgesiz"]["sayfa_dogru"]) for r in ic]
    sonuc["fark_dogru_sayfa_yp"] = [round(x * 100, 1) for x in eslestirilmis_fark(a, b)]
    return sonuc
