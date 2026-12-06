import httpx

from app.core.config import settings
from app.llm.base import LLMClient


class OllamaClient(LLMClient):
    """Yerel Llama 3 — öğrenci verisi kurum dışına çıkmaz."""

    name = "ollama"
    dis_servis = False

    def generate(self, system, prompt, json_mode=False, baglam=None):
        body = {"model": settings.ollama_model, "system": system, "prompt": prompt, "stream": False}
        if json_mode:
            body["format"] = "json"
        r = httpx.post(f"{settings.ollama_base_url}/api/generate", json=body, timeout=180)
        r.raise_for_status()
        return r.json()["response"]
