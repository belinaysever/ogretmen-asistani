"""ChromaDepo için gömme (embedding) üretimi."""
import httpx

from app.core.config import settings


def gomme(metinler: list[str]) -> list[list[float]]:
    if settings.embedding_provider == "openai":
        r = httpx.post(
            "https://api.openai.com/v1/embeddings",
            headers={"Authorization": f"Bearer {settings.openai_api_key.strip()}"},
            json={"model": settings.openai_embedding_model, "input": metinler},
            timeout=60,
        )
        r.raise_for_status()
        return [d["embedding"] for d in r.json()["data"]]
    r = httpx.post(
        f"{settings.ollama_base_url}/api/embed",
        json={"model": settings.ollama_embedding_model, "input": metinler},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["embeddings"]
