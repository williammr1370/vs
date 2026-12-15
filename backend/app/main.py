# backend/app/main.py
import logging
import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# Cargar variables de entorno desde backend/.env
_BACKEND_ENV = Path(__file__).resolve().parent.parent / ".env"
if _BACKEND_ENV.exists():
    load_dotenv(_BACKEND_ENV)
else:
    load_dotenv()

from . import models
from .database import engine
from .routers import video_search, videos

# Verificar/Crear tablas en la base de datos al iniciar
print("🔨 Verificando/Creando tablas en la base de datos...")
models.Base.metadata.create_all(bind=engine)
print("✅ Tablas listas")

app = FastAPI(
    title="57 Channels API",
    version="1.0.0",
    description="API para analítica de videos de YouTube",
)

# ========== CONFIGURACIÓN CORS ==========
origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "https://vs-alpha-seven.vercel.app",
    "https://57channels.bmat.info",
    "https://57channels.m3trik4.com",
    "https://vs-km08.onrender.com",
    "https://videostreaming.bmat.info",
]

allowed_origins_env = os.getenv("ALLOWED_ORIGINS")
if allowed_origins_env:
    origins.extend(
        [origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()]
    )

origins = list(dict.fromkeys(origins))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# ========== MIDDLEWARE DE LOGGING ==========
logging.basicConfig(level=logging.INFO)


class LogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        logging.info(f"📡 {request.method} {request.url}")
        return await call_next(request)


app.add_middleware(LogMiddleware)


# ========== ENDPOINTS BÁSICOS ==========
@app.get("/")
def root():
    return {"message": "57 Channels API funcionando", "status": "ok"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "database": "connected"}


# ========== RUTAS DE LA API ==========
app.include_router(videos.router)
app.include_router(video_search.router)


# ========== MANEJO DE ERRORES GLOBAL ==========
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logging.error(f"Error no controlado: {exc}")
    return JSONResponse(
        status_code=500,
        content={"message": "Error interno del servidor", "detail": str(exc)},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
