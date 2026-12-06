"""Türkçe için basit metin normalleştirme ve sözcük kökü yaklaşımı."""
import re

_TR_BUYUK = str.maketrans({"I": "ı", "İ": "i"})
_KOK_UZUNLUGU = 5  # Türkçe eklemeli yapı için kaba kök: ilk 5 harf ("hücrenin" -> "hücre")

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


def tokenler(metin: str) -> list[str]:
    kelimeler = re.findall(r"[a-zçğıöşüâîû0-9]+", normalize(metin))
    return [k[:_KOK_UZUNLUGU] for k in kelimeler if len(k) > 2 and k not in DURAK]


def cumleler(metin: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<=[.!?])\s+", metin.strip()) if c.strip()]


def icerir_mi(buyuk: str, parca: str) -> bool:
    """Alıntı kontrolü: boşluk/büyük-küçük harf farkını yok sayar."""
    return normalize(parca) in normalize(buyuk)
