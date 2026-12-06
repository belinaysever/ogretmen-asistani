from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["sistem"])


@router.get("/health")
def health():
    model_adi = {
        "groq": settings.groq_model,
        "openai": settings.openai_model,
        "ollama": settings.ollama_model,
    }.get(settings.llm_provider, "fake")
    return {
        "durum": "ok",
        "llm": settings.llm_provider,
        "model": model_adi,
        "yedek_aktif": settings.llm_yedek_fake,
        "arama": settings.vector_store,
    }
