"""OpenAI uyumlu sohbet API'leri: OpenAI (GPT-4o) ve Groq (Llama modelleri).

İkisi de veriyi kurum dışındaki bir servise gönderir (dis_servis=True): öğrenci verisi işleyen
ajanlar DIS_LLM_OGRENCI_VERISI_IZNI=true olmadan bu sağlayıcılarla çalışmaz (rapor §9).
"""
import time

import httpx

from app.core.config import settings
from app.llm.base import LLMClient


class _OpenAIUyumlu(LLMClient):
    dis_servis = True
    adres: str
    anahtar: str
    model: str

    def _post(self, govde: dict) -> httpx.Response:
        r = None
        for deneme in range(4):
            r = httpx.post(self.adres, headers={"Authorization": f"Bearer {self.anahtar}"}, json=govde, timeout=90)
            if r.status_code != 429 or deneme == 3:
                break
            if r.headers.get("x-should-retry", "").lower() == "false":
                break
            try:
                bekle = float(r.headers.get("retry-after") or (3.0 * (deneme + 1)))
            except ValueError:
                bekle = 3.0 * (deneme + 1)
            if bekle > 35.0:  # günlük kota dolmuşsa bekletmeden hızlı hata/yedek
                break
            time.sleep(max(bekle, 1.5))
        assert r is not None
        return r

    def generate(self, system, prompt, json_mode=False, baglam=None):
        if not self.anahtar:
            raise RuntimeError(f"{self.name}: API anahtarı .env dosyasında tanımlı değil")
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        r = self._post(body)
        if r.status_code in (400, 404) and "model" in r.text.lower():
            raise RuntimeError(f"{self.name}: '{self.model}' modeli kullanılamıyor; .env dosyasındaki "
                               f"model adını sağlayıcının güncel model listesinden seçin. Yanıt: {r.text[:200]}")
        if json_mode and r.status_code == 400 and "json" in r.text.lower():
            try:
                ham_aday = r.json().get("error", {}).get("failed_generation", "")
            except Exception:
                ham_aday = ""
            if "{" in ham_aday and "}" in ham_aday:
                return ham_aday
            esnek_govde = {k: v for k, v in body.items() if k != "response_format"}
            r = self._post(esnek_govde)
        if r.status_code == 401:
            raise RuntimeError(f"{self.name}: API anahtarı geçersiz (401)")
        if r.status_code == 429:
            raise RuntimeError(f"{self.name}: istek kotası doldu (429); biraz bekleyip tekrar deneyin")
        if r.status_code >= 400:
            raise RuntimeError(f"{self.name} HTTP {r.status_code}: {r.text[:240]}")
        return r.json()["choices"][0]["message"]["content"]


class OpenAIClient(_OpenAIUyumlu):
    name = "openai"

    def __init__(self):
        self.adres = "https://api.openai.com/v1/chat/completions"
        self.anahtar = settings.openai_api_key.strip()
        self.model = settings.openai_model


class GroqClient(_OpenAIUyumlu):
    name = "groq"

    def __init__(self):
        self.adres = "https://api.groq.com/openai/v1/chat/completions"
        self.anahtar = settings.groq_api_key.strip()
        self.model = settings.groq_model
