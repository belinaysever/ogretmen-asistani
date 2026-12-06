from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    app_env: str = "development"
    # Oturum anahtarlarını imzalar. Üretimde mutlaka uzun ve rastgele bir değer verin.
    secret_key: str = "degistir-bunu"
    token_sure_dakika: int = 480
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Yalnız geliştirme/test: X-Kullanici-Id başlığıyla şifresiz kimlik. Üretimde her zaman kapalı.
    gelistirme_kimlik_basligi: bool = False

    # Varsayılan SQLite: Docker/PostgreSQL olmadan da çalışır.
    database_url: str = "sqlite:///./dev.db"
    # Geliştirmede veritabanı boşsa sentetik örnek veri yüklenir (gerçek öğrenci verisi değil).
    ornek_veri: bool = True
    upload_dir: str = "../data/uploads"

    # RAG: "yerel" = veritabanındaki pasajlar üzerinde BM25 (ek servis gerekmez)
    #      "chroma" = ChromaDB + gömme modeli (docker compose up chroma)
    vector_store: str = "yerel"
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    embedding_provider: str = "ollama"  # chroma modunda: ollama | openai
    ollama_embedding_model: str = "nomic-embed-text"
    openai_embedding_model: str = "text-embedding-3-small"
    rag_k: int = 5
    # En iyi pasaj sorgu terimlerinin bu oranından azını içeriyorsa "yetersiz kaynak"
    rag_min_kapsam: float = 0.3

    llm_provider: str = "fake"  # fake | groq | openai | ollama
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # Rapor §9: izin/hukuki dayanak yoksa dış LLM servisine öğrenci verisi gönderilmez.
    dis_llm_ogrenci_verisi_izni: bool = False

    # Rapor §5d: kontrolsüz döngü ve sınırsız API çağrısı yasak
    agent_max_llm_calls: int = 4
    agent_max_json_deneme: int = 2
    # Kullanıcı başına dakikalık LLM uç nokta çağrı sınırı (0 = kapalı)
    llm_rate_limit_dakika: int = 30
    # Demo güvenliği: dış LLM (groq/openai/ollama) bağlantı veya kota hatası verirse sahte modele düşer
    llm_yedek_fake: bool = False

    @field_validator("groq_api_key", "openai_api_key", "secret_key", mode="before")
    @classmethod
    def _kirp(cls, v):
        return v.strip() if isinstance(v, str) else v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

if settings.app_env != "development" and settings.secret_key in ("degistir-bunu", ""):
    raise RuntimeError("Üretim ortamında SECRET_KEY ayarlanmalı (uzun, rastgele bir değer).")
