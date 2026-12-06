"""Ajan temel sınıfı (rapor §5d).

- Her ajanın tek bir gerekli yetkisi vardır; başka ajanın yetkisini devralamaz.
- LLM çağrı sayısı ve JSON düzeltme denemesi sınırlıdır (kontrolsüz döngü yok).
- Çıktı her zaman şemaya göre doğrulanır; geçersizse taslak üretilmez.
- Ajanlar veritabanına yazmaz, dışarıya gönderim yapmaz: yalnız taslak döndürür.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.core.roles import Yetki
from app.llm.base import LLMClient, json_coz


class AjanHatasi(Exception):
    pass


class YetersizKaynak(AjanHatasi):
    """Kaynak bulunamadığında ajan uydurmak yerine bunu fırlatır."""


class SinirAsildi(AjanHatasi):
    pass


class CiktiGecersiz(AjanHatasi):
    pass


class ModelHatasi(AjanHatasi):
    """Sağlayıcıya ulaşılamadı veya istek reddedildi."""


class VeriIzniYok(AjanHatasi):
    """Öğrenci verisinin dış LLM servisine gönderilmesine izin verilmemiş (rapor §9)."""


@dataclass
class AjanSonucu:
    taslak: dict
    kaynaklar: list[dict] = field(default_factory=list)
    uyarilar: list[str] = field(default_factory=list)
    belirsiz: bool = False


S = TypeVar("S", bound=BaseModel)


class Ajan(ABC):
    ad: str
    gerekli_yetki: Yetki
    ogrenci_verisi_isler: bool = False

    def __init__(self, llm: LLMClient):
        self.llm = llm
        self.llm_cagri_sayisi = 0
        self.yedek_uyarisi: str | None = None
        if self.ogrenci_verisi_isler and llm.dis_servis and not settings.dis_llm_ogrenci_verisi_izni:
            raise VeriIzniYok(
                f"{self.ad}: öğrenci verisi dış servise ({llm.name}) gönderilemez. "
                "Yerel model (ollama) kullanın veya kurum izni varsa DIS_LLM_OGRENCI_VERISI_IZNI=true yapın."
            )

    def llm_cagir(self, system: str, prompt: str, baglam: dict | None = None) -> str:
        self.llm_cagri_sayisi += 1
        if self.llm_cagri_sayisi > settings.agent_max_llm_calls:
            raise SinirAsildi(f"{self.ad}: LLM çağrı sınırı ({settings.agent_max_llm_calls}) aşıldı")
        try:
            yanit = self.llm.generate(system, prompt, json_mode=True, baglam=baglam)
        except AjanHatasi:
            raise
        except Exception as e:  # ağ hatası, geçersiz anahtar, kota
            raise ModelHatasi(f"Dil modeline ulaşılamadı ({self.llm.name}): {e}") from e
        if getattr(self.llm, "yedek_kullanildi", False):
            neden = getattr(self.llm, "yedek_nedeni", "")
            self.yedek_uyarisi = (
                f"Canlı model geçici olarak erişilemediği için çevrimdışı güvenli yedek kullanıldı ({neden})."
            )
        return yanit

    def json_uret(self, system: str, prompt: str, sema: type[S], baglam: dict | None = None) -> S:
        hata = None
        for _ in range(settings.agent_max_json_deneme):
            ek = f"\n\nÖNCEKİ ÇIKTI GEÇERSİZDİ ({hata}). Yalnız şemaya uygun JSON döndür." if hata else ""
            ham = self.llm_cagir(system, prompt + ek, baglam)
            try:
                return sema.model_validate(json_coz(ham))
            except (ValueError, ValidationError) as e:
                hata = str(e)[:300]
        raise CiktiGecersiz(f"{self.ad}: model geçerli JSON üretemedi: {hata}")

    @abstractmethod
    def calistir(self, girdi: dict) -> AjanSonucu: ...
