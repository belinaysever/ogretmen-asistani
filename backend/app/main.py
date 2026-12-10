from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401  (tabloları kaydeder)
from app.api.routes import denetim, dersler, health, kullanicilar, odevler, ogrenciler, sorular, taslaklar
from app.core.config import settings
from app.db import gecis
from app.db.session import SessionLocal


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Şema Alembic geçişleriyle güncellenir (backend/migrations). Model değişince:
    #   alembic revision --autogenerate -m "açıklama"
    gecis.guncelle()
    if settings.app_env == "development" and settings.ornek_veri:
        from app.seed import ornek_veri_yukle

        with SessionLocal() as db:
            ornek_veri_yukle(db)
    yield


app = FastAPI(
    title="Öğretmen Asistanı API",
    version="0.2.0",
    description="Kaynak gösteren RAG ve öğretmen onaylı üç ajan. Kimlik: Authorization: Bearer <token>.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)

DENETLENEN_RET = {401, 409, 422}  # 403'ler oluştukları yerde ayrıntılı olarak yazılır


@app.exception_handler(HTTPException)
async def _reti_denetle(request: Request, exc: HTTPException):
    """İş kuralı gereği reddedilen her girişim de işlem geçmişine yazılır (rapor §6, §9)."""
    if exc.status_code in DENETLENEN_RET and not getattr(request.state, "denetlendi", False):
        from app.models import Kullanici
        from app.services import denetim

        kimlik = getattr(request.state, "aktor_id", None)
        with SessionLocal() as db:
            k = db.get(Kullanici, kimlik) if kimlik else None
            yontem = ("anahtar" if request.headers.get("authorization") else
                      "baslik" if request.headers.get("x-kullanici-id") else "yok")
            denetim.kaydet(
                db, f"{request.method} {request.url.path}", k.rol if k else "bilinmiyor",
                k.id if k else None, hedef=request.url.path[:120], sonuc="reddedildi",
                ayrinti={"http": exc.status_code, "neden": str(exc.detail)[:300],
                         **({"kimlik_yontemi": yontem} if not k else {})},
            )
    return await http_exception_handler(request, exc)


for r in (health, kullanicilar, dersler, sorular, taslaklar, odevler, ogrenciler, denetim):
    app.include_router(r.router)

# Tek port demo modu: frontend/dist derlenmişse aynı FastAPI sunucusundan (http://localhost:8000) sunulur.
_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (_FRONTEND_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(_FRONTEND_DIST / "assets")), name="frontend-assets")


@app.get("/", include_in_schema=False)
def _portal_index():
    index_dosya = _FRONTEND_DIST / "index.html"
    if index_dosya.is_file():
        return FileResponse(
            index_dosya,
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
    return {
        "uygulama": "Öğretmen Asistanı API",
        "docs": "/docs",
        "ipucu": "Web arayüzünü tek porttan açmak için frontend klasöründe 'npm run build' çalıştırın.",
    }
