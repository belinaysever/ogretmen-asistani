"""Model katmanı: sağlayıcıdan bağımsız arayüz (GPT-4o / Llama 3 karşılaştırması için)."""
import json
import re
from abc import ABC, abstractmethod


class LLMClient(ABC):
    name: str
    dis_servis: bool  # True ise veri kurum dışına çıkar (rapor §9)

    @abstractmethod
    def generate(
        self, system: str, prompt: str, json_mode: bool = False, baglam: dict | None = None
    ) -> str:
        """baglam: yalnız FakeLLM'in kullandığı yapılandırılmış girdi; gerçek modeller prompt'u okur."""


def json_coz(metin: str) -> dict:
    """Model çıktısındaki JSON'u ayıklar (<think> bloklarını ve ```json çitlerini temizler)."""
    metin = re.sub(r"<think>.*?</think>", "", metin, flags=re.S).strip()
    blok = re.search(r"```(?:json)?\s*(.*?)```", metin, re.S)
    if blok:
        metin = blok.group(1)
    else:
        bas, son = metin.find("{"), metin.rfind("}")
        if bas != -1 and son != -1:
            metin = metin[bas : son + 1]
    veri = json.loads(metin)
    if not isinstance(veri, dict):
        raise ValueError("JSON nesnesi bekleniyordu")
    return veri


class YedekliLLM(LLMClient):
    """Birincil model (ör. Groq) ağ/kota hatası verirse kesintisiz demo için sahte yedeğe geçer.

    Veri gizliliği kuralı (dis_servis) birincil modelden devralınır; izin yoksa yine engellenir.
    Yedek kullanıldığında `yedek_kullanildi` ve `yedek_nedeni` alanları şeffaf uyarı için doldurulur.
    """

    def __init__(self, asil: LLMClient, yedek: LLMClient):
        self.asil = asil
        self.yedek = yedek
        self.name = asil.name
        self.dis_servis = asil.dis_servis
        self.yedek_kullanildi = False
        self.yedek_nedeni = ""

    def generate(self, system, prompt, json_mode=False, baglam=None) -> str:
        try:
            self.yedek_kullanildi = False
            self.yedek_nedeni = ""
            self.name = self.asil.name
            return self.asil.generate(system, prompt, json_mode=json_mode, baglam=baglam)
        except Exception as e:
            self.yedek_kullanildi = True
            self.yedek_nedeni = str(e)[:200]
            self.name = f"{self.asil.name}->fake"
            return self.yedek.generate(system, prompt, json_mode=json_mode, baglam=baglam)


def get_llm() -> LLMClient:
    from app.core.config import settings
    from app.llm.fake import FakeLLM

    if settings.llm_provider == "groq":
        from app.llm.openai_client import GroqClient

        asil: LLMClient = GroqClient()
    elif settings.llm_provider == "openai":
        from app.llm.openai_client import OpenAIClient

        asil = OpenAIClient()
    elif settings.llm_provider == "ollama":
        from app.llm.ollama_client import OllamaClient

        asil = OllamaClient()
    else:
        return FakeLLM()

    if settings.llm_yedek_fake:
        return YedekliLLM(asil, FakeLLM())
    return asil
