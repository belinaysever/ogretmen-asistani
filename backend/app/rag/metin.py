"""Türkçe için basit metin normalleştirme ve sözcük kökü yaklaşımı."""
import re

_TR_BUYUK = str.maketrans({"I": "ı", "İ": "i"})
_KOK_UZUNLUGU = 5  # Türkçe eklemeli yapı için kaba kök: ilk 5 harf ("hücrenin" -> "hücre")
_UNLULER = frozenset("aeıioöuüâîû")
_YUMUSAMA_TERS = {"b": "p", "c": "ç", "d": "t", "ğ": "k"}

DURAK = {
    "ve", "ile", "bir", "bu", "şu", "için", "gibi", "olan", "olarak", "daha", "çok", "her",
    "ama", "fakat", "kadar", "sonra", "önce", "veya", "yani", "ise", "değil", "hem", "nasıl",
    "neden", "hangi", "nedir", "olur", "eder", "vardır", "yoktur", "the", "and",
    # Soru kalıpları: içerik taşımaz, alakasız pasajlarla sahte eşleşme üretir
    "oluşur", "oluşan", "hangisi", "hangisidir", "nelerdir", "nerede", "neresi", "neresidir",
    "nereye", "kaç", "midir", "mıdır", "mudur", "müdür", "açıklayınız", "yapar", "yapılır",
}


def normalize(metin: str) -> str:
    return re.sub(r"\s+", " ", metin.translate(_TR_BUYUK).lower()).strip()


def _kok_cikar(kelime: str) -> str:
    """5 harf kök sınırındaki Türkçe ünsüz yumuşamalarını (kitabı->kitap, örneği->örnek, sonucu->sonuç) dengeler."""
    if len(kelime) > _KOK_UZUNLUGU and kelime[_KOK_UZUNLUGU] in _UNLULER:
        son = kelime[_KOK_UZUNLUGU - 1]
        if son in _YUMUSAMA_TERS:
            return kelime[: _KOK_UZUNLUGU - 1] + _YUMUSAMA_TERS[son]
    return kelime[:_KOK_UZUNLUGU]


def tokenler(metin: str) -> list[str]:
    kelimeler = re.findall(r"[a-zçğıöşüâîû0-9]+", normalize(metin))
    return [_kok_cikar(k) for k in kelimeler if len(k) > 2 and k not in DURAK]


def cumleler(metin: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<=[.!?])\s+", metin.strip()) if c.strip()]


def icerir_mi(buyuk: str, parca: str) -> bool:
    """Alıntı kontrolü: boşluk/büyük-küçük harf farkını yok sayar."""
    return normalize(parca) in normalize(buyuk)
