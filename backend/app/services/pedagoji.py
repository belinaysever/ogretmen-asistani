"""Pedagojik güvenlik, önyargı, sınıf düzeyi ve rubrik sapması denetimleri (rapor §9 madde 2, 4, 6).

Model çıktılarında veya düzenlemelerde:
1. Yargılayıcı / etiketleyici / akran kıyaslayıcı / tıbbi-teşhis koyucu ifadeleri yakalar.
2. Öğrenci sınıf düzeyine (ör. 5–8. sınıf) uymayan aşırı karmaşık veya akademik jargonlu dili işaretler.
3. Rubrik ölçütü puanlamasında kanıt-puan-gerekçe çelişkisini (rubrik sapması) tespit eder.
"""
import re

from app.rag.metin import cumleler

# Yargılayıcı, etiketleyici, kıyaslayıcı veya teşhis koyucu kalıplar
_ONYARGI_KALIPLARI: list[tuple[str, re.Pattern[str]]] = [
    ("etiketleyici ifade ('tembel')", re.compile(r"\btembel\w*\b", re.IGNORECASE)),
    ("etiketleyici ifade ('başarısız öğrenci/çocuk')", re.compile(r"\bbaşarısız\s+(?:bir\s+)?(?:öğrenci|çocuk)\w*", re.IGNORECASE)),
    ("zekâ/kapasite yargısı", re.compile(r"\b(?:zeka|zekâ|kapasite|kabiliyet|yetenek)\w*\s+(?:yetersiz|düşük|zayıf|eksik)\w*|\b(?:yetersiz|düşük)\s+(?:zeka|zekâ|kapasite)\w*|\bkabiliyetsiz\w*|\bkapasitesiz\w*", re.IGNORECASE)),
    ("umutsuzluk/etiketleme", re.compile(r"\bumutsuz\s+vaka\b|\bhiçbir\s+şey\s+öğrenemez\b|\banlamıyor\b", re.IGNORECASE)),
    ("disiplin etiketlemesi", re.compile(r"\bdisiplinsiz\w*|\byaramaz\w*|\bsorumsuz\w*", re.IGNORECASE)),
    ("akran kıyaslaması", re.compile(r"\bsınıfın\s+en\s+(?:kötü|geri|zayıf|başarısız)\w*|\barkadaşlarından\s+geri\w*", re.IGNORECASE)),
    ("yetkisiz tanı/teşhis ifadesi", re.compile(r"\b(?:disleksi|dehb|hiperaktivite|öğrenme\s+güçlüğü|dikkat\s+eksikliği)\s*(?:var|teşhis|tanı|hastası)?\b", re.IGNORECASE)),
]

# Ortaokul/ilkokul öğrencisine uygun olmayan ağır akademik jargon
_AKADEMIK_JARGON = re.compile(
    r"\b(?:epistemolojik|ontolojik|aksiyomatik|paradigma\w*|heuristik|metodolojik|hermeneutik|fenomenolojik|dikotomik)\b",
    re.IGNORECASE,
)

_OLUMLU_GEREKCE_RE = re.compile(
    r"\b(?:tam\s+ve\s+doğru|eksiksiz|kusursuz|çok\s+iyi\s+açıklamış|tamamen\s+doğru)\b",
    re.IGNORECASE,
)
_OLUMSUZ_GEREKCE_RE = re.compile(
    r"\b(?:hiç\s+değinmemiş|tamamen\s+yanlış|yanıt\s+boş|hiç\s+açıklamamış|ilgisiz\s+yanıt)\b",
    re.IGNORECASE,
)


def onyargi_ve_etiket_denetle(metin: str) -> list[str]:
    """Metinde yargılayıcı, etiketleyici, kıyaslayıcı veya teşhis koyucu dil varsa uyarı döndürür."""
    if not metin or not metin.strip():
        return []
    bulunanlar: list[str] = []
    for etiket, kalip in _ONYARGI_KALIPLARI:
        if kalip.search(metin):
            bulunanlar.append(etiket)
    if not bulunanlar:
        return []
    return [
        "Pedagojik önyargı/etiketleme uyarısı: Metinde öğrenciyi etiketleyen veya kıyaslayan ifade tespit edildi ("
        + ", ".join(bulunanlar)
        + "). Yapıcı ve gözleme dayalı dil kullanın."
    ]


def duzey_uygunlugu_denetle(metin: str, sinif: int = 5) -> list[str]:
    """Öğrenciye yönelik geri bildirimin sınıf düzeyine uygunluğunu denetler."""
    if not metin or not metin.strip():
        return []
    uyarilar: list[str] = []
    jargonlar = sorted({m.group(0).lower() for m in _AKADEMIK_JARGON.finditer(metin)})
    if sinif <= 8 and jargonlar:
        uyarilar.append(
            f"Öğrenci düzeyine uyum uyarısı ({sinif}. sınıf): Geri bildirimde sınıf düzeyinin üzerinde "
            f"akademik terimler var ({', '.join(jargonlar)}); sadeleştirin."
        )
    cumle_listesi = cumleler(metin)
    if sinif <= 8 and cumle_listesi:
        en_uzun = max(len(c.split()) for c in cumle_listesi)
        hedef_ust = 28 if sinif <= 6 else 34
        if en_uzun > hedef_ust:
            uyarilar.append(
                f"Öğrenci düzeyine uyum uyarısı ({sinif}. sınıf): {en_uzun} sözcüklük uzun/karmaşık cümle "
                "tespit edildi; daha kısa ve anlaşılır cümlelere bölünmesi önerilir."
            )
    return uyarilar


def rubrik_sapmasi_denetle(olcutler: list[dict]) -> list[str]:
    """Rubrik ölçütü puanlarında kanıt-gerekçe-puan çelişkisini (rubrik sapması) yakalar."""
    uyarilar: list[str] = []
    for o in olcutler:
        puan = o.get("puan_onerisi")
        maks = float(o.get("max_puan") or 10)
        if puan is None or maks <= 0:
            continue
        oran = float(puan) / maks
        kanit = str(o.get("kanit") or "").strip()
        gerekce = str(o.get("gerekce") or "").strip()
        ad = o.get("olcut", "Ölçüt")

        if oran >= 0.85 and not kanit:
            uyarilar.append(
                f"Rubrik sapması uyarısı ('{ad}'): Öğrenci yanıtından kanıt gösterilmeden yüksek puan "
                f"({puan}/{maks}) önerildi."
            )
        elif oran == 0.0 and kanit and _OLUMLU_GEREKCE_RE.search(gerekce):
            uyarilar.append(
                f"Rubrik sapması uyarısı ('{ad}'): Kanıt ve olumlu gerekçeye rağmen 0/{maks} puan önerildi."
            )
        elif oran >= 0.85 and _OLUMSUZ_GEREKCE_RE.search(gerekce):
            uyarilar.append(
                f"Rubrik sapması uyarısı ('{ad}'): Olumsuz gerekçeye rağmen yüksek puan ({puan}/{maks}) önerildi."
            )
    return uyarilar
