"""API anahtarı ve ağ olmadan uçtan uca akışı denemek için deterministik sahte model.

Gerçek bir model değildir; yalnız şemaya uygun, kaynağa dayalı örnek çıktı üretir.
Kalite ölçümleri (rapor §8) gerçek modelle yapılmalıdır.
"""
import json
import re

from app.llm.base import LLMClient
from app.rag.metin import cumleler, tokenler

UYARI = "Sahte model çıktısı (LLM_PROVIDER=fake); gerçek modelle değerlendirin."


class FakeLLM(LLMClient):
    name = "fake"
    dis_servis = False

    def generate(self, system, prompt, json_mode=False, baglam=None):
        gorev = (baglam or {}).get("gorev")
        uretici = {"soru": _soru, "degerlendirme": _degerlendirme, "rapor": _rapor, "qa": _qa}.get(gorev)
        if uretici is None:
            return "{}" if json_mode else "sahte yanıt"
        return json.dumps(uretici(baglam), ensure_ascii=False)


def _uzun_kelimeler(metin: str) -> list[str]:
    return sorted(set(re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü]{6,}", metin)), key=len, reverse=True)


def _soru(b: dict) -> dict:
    sorular = []
    pasajlar = b["pasajlar"]
    for i in range(b["adet"]):
        p = pasajlar[i % len(pasajlar)]
        cumle_listesi = cumleler(p["metin"]) or [p["metin"]]
        cumle = cumle_listesi[(i // len(pasajlar)) % len(cumle_listesi)]
        kelimeler = _uzun_kelimeler(cumle) or [cumle.split()[0]]
        cevap = kelimeler[0]
        if b["soru_turu"] == "coktan_secmeli":
            celdiriciler = [k for k in _uzun_kelimeler(" ".join(x["metin"] for x in pasajlar))
                            if k.lower() != cevap.lower()][:3]
            secenekler = sorted([cevap, *celdiriciler])
            metin = "Boşluğa hangisi gelmelidir? " + cumle.replace(cevap, "_____", 1)
        elif b["soru_turu"] == "dogru_yanlis":
            secenekler, cevap = ["Doğru", "Yanlış"], "Doğru"
            metin = f"Aşağıdaki ifade doğru mudur? \"{cumle}\""
        else:
            secenekler = []
            metin = f"Kaynağa göre açıklayınız: {cumle.replace(cevap, '_____', 1)}"
        sorular.append({
            "soru": metin, "secenekler": secenekler, "cevap_anahtari": cevap,
            "kazanim_etiketi": b["kazanim_kodu"], "kaynak_pasaj": p["id"],
            "kaynak_alinti": cumle, "guven_uyarisi": UYARI,
        })
    return {"sorular": sorular}


def _degerlendirme(b: dict) -> dict:
    yanit = b["yanit"]
    ilk = (cumleler(yanit) or [yanit])[0]
    kelime_sayisi = len(yanit.split())
    oran = min(1.0, kelime_sayisi / 60)
    return {
        "olcutler": [
            {
                "olcut": o["olcut"],
                "kanit": ilk,
                "puan_onerisi": round(o["max_puan"] * oran * 2) / 2,
                "gerekce": f"Yanıt {kelime_sayisi} sözcük; uzunluğa dayalı sahte puan. {UYARI}",
                "belirsiz": kelime_sayisi < 15,
            }
            for o in b["olcutler"]
        ],
        "genel_geri_bildirim": "Yanıtını kaynaktaki kavramlarla destekleyerek genişletebilirsin.",
    }


def _rapor(b: dict) -> dict:
    o = b["ozet"]
    sablon = b.get("sablon", "genel_gelisim")
    giris = {
        "genel_gelisim": "Sayın veli, dönem içi gelişim kayıtlarına ilişkin değerlendirmemiz aşağıdadır.",
        "odev_katilim": "Sayın veli, ödev teslim düzeni ve ders içi katılım kayıtlarına ilişkin özetimiz aşağıdadır.",
        "destek_isbirligi": "Sayın veli, okul-aile iş birliği kapsamında destek ve takip planı özetimiz aşağıdadır.",
    }.get(sablon, "Sayın veli,")
    parcalar = []
    if o["olumlu"]:
        parcalar.append("Olumlu gelişmeler: " + " ".join(o["olumlu"]))
    if o["destek"]:
        parcalar.append("Birlikte çalışabileceğimiz alanlar: " + " ".join(o["destek"]))
    if o["eksik"]:
        parcalar.append("Not: " + " ".join(o["eksik"]))
    return {
        "olumlu_gelismeler": o["olumlu"],
        "destek_alanlari": o["destek"],
        "eksik_veriler": o["eksik"],
        "veli_metni": giris + " " + " ".join(parcalar or ["bu dönem için yeterli kayıt yok."]),
    }


def _qa(b: dict) -> dict:
    """Değerlendirme için: pasaj varsa soruyla en çok örtüşen cümleyi döndürür; yoksa yanıtsız kalır."""
    soru = set(tokenler(b["soru"]))
    if not b.get("pasajlar"):
        return {"yanit": "", "sayfa": None, "yanitsiz": True}
    en_iyi = max(
        ((p["id"], c) for p in b["pasajlar"] for c in (cumleler(p["metin"]) or [p["metin"]])),
        key=lambda x: len(soru & set(tokenler(x[1]))),
    )
    return {"yanit": en_iyi[1], "kaynak_pasaj": en_iyi[0], "yanitsiz": False}
