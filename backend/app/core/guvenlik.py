"""Şifre özeti ve oturum anahtarı (JWT, HS256) — yalnız Python standart kütüphanesiyle.

- Şifreler PBKDF2-SHA256 (200.000 tur, rastgele tuz) ile saklanır; düz metin hiçbir yerde tutulmaz.
- Oturum anahtarı imzalıdır ve süresi dolar; rol anahtardan değil her istekte veritabanından okunur.
"""
import base64
import hashlib
import hmac
import json
import secrets
import time
from collections import deque

from fastapi import HTTPException

from app.core.config import settings

_TUR = 200_000
_MAX_HIZ_ANAHTAR = 10_000


class HizSiniri:
    """Bellek sınırı olan kayan pencere hız sınırlayıcı (DoS / API kota koruması)."""

    def __init__(self, pencere_sn: int = 60, max_anahtar: int = _MAX_HIZ_ANAHTAR):
        self.pencere_sn = pencere_sn
        self.max_anahtar = max_anahtar
        self._kayitlar: dict[str, deque[float]] = {}

    def _temizle(self, simdi: float) -> None:
        esik = simdi - self.pencere_sn
        boslar = []
        for k, q in self._kayitlar.items():
            while q and q[0] < esik:
                q.popleft()
            if not q:
                boslar.append(k)
        for k in boslar:
            del self._kayitlar[k]
        if len(self._kayitlar) >= self.max_anahtar:
            en_eski = min(self._kayitlar, key=lambda k: self._kayitlar[k][-1])
            del self._kayitlar[en_eski]

    def kontrol_ve_kaydet(self, anahtar: str, limit: int) -> None:
        if limit <= 0:
            return
        simdi = time.time()
        esik = simdi - self.pencere_sn
        q = self._kayitlar.get(anahtar)
        if q is not None:
            while q and q[0] < esik:
                q.popleft()
        else:
            if len(self._kayitlar) >= self.max_anahtar:
                self._temizle(simdi)
            q = deque()
            self._kayitlar[anahtar] = q
        if len(q) >= limit:
            raise HTTPException(429, f"Çok fazla yapay zeka isteği. Lütfen {self.pencere_sn} saniye bekleyin.")
        q.append(simdi)

    def temizle(self) -> None:
        self._kayitlar.clear()


llm_hiz_siniri = HizSiniri(pencere_sn=60)


def sifre_hashle(sifre: str) -> str:
    tuz = secrets.token_hex(16)
    ozet = hashlib.pbkdf2_hmac("sha256", sifre.encode(), tuz.encode(), _TUR)
    return f"pbkdf2_sha256${_TUR}${tuz}${ozet.hex()}"


def sifre_dogrula(sifre: str, kayit: str | None) -> bool:
    if not kayit:
        return False
    try:
        _, tur, tuz, ozet = kayit.split("$")
        hesap = hashlib.pbkdf2_hmac("sha256", sifre.encode(), tuz.encode(), int(tur))
    except ValueError:
        return False
    return hmac.compare_digest(hesap.hex(), ozet)


def _b64(veri: bytes) -> str:
    return base64.urlsafe_b64encode(veri).rstrip(b"=").decode()


def _b64coz(metin: str) -> bytes:
    return base64.urlsafe_b64decode(metin + "=" * (-len(metin) % 4))


def _imza(govde: str) -> str:
    return _b64(hmac.new(settings.secret_key.encode(), govde.encode(), hashlib.sha256).digest())


def token_uret(kullanici_id: int, sure_dakika: int | None = None) -> str:
    simdi = int(time.time())
    baslik = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    yuk = _b64(json.dumps({
        "sub": str(kullanici_id), "iat": simdi,
        "exp": simdi + 60 * (sure_dakika or settings.token_sure_dakika),
    }).encode())
    govde = f"{baslik}.{yuk}"
    return f"{govde}.{_imza(govde)}"


def token_coz(token: str) -> int | None:
    """Geçerliyse kullanıcı kimliğini, değilse None döndürür."""
    try:
        baslik, yuk, imza = token.split(".")
        if not hmac.compare_digest(imza, _imza(f"{baslik}.{yuk}")):
            return None
        if json.loads(_b64coz(baslik)).get("alg") != "HS256":
            return None
        veri = json.loads(_b64coz(yuk))
        if int(veri["exp"]) < time.time():
            return None
        return int(veri["sub"])
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None
