# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

# Importar modelos y base de datos
from .database import engine
from . import models

# ✅ Crear tablas en la base de datos al iniciar
print("🔨 Verificando/Creando tablas en la base de datos...")
models.Base.metadata.create_all(bind=engine)
print("✅ Tablas listas")

# Crear la aplicación FastAPI
app = FastAPI(
    title="Proyecto VS API",
    version="1.0.0",
    description="API para analítica de videos de YouTube"
)

# ========== CONFIGURACIÓN CORS ==========
# Orígenes permitidos (desarrollo + producción)
origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "https://vs-alpha-seven.vercel.app",
    "https://vs-km08.onrender.com",
    "https://videostreaming.bmat.info",
]

# Si hay variable de entorno ALLOWED_ORIGINS, usarla
allowed_origins_env = os.getenv("ALLOWED_ORIGINS")
if allowed_origins_env:
    origins.extend([origin.strip() for origin in allowed_origins_env.split(",")])

# Eliminar duplicados manteniendo orden
origins = list(dict.fromkeys(origins))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# ========== MIDDLEWARE DE LOGGING (opcional) ==========
from starlette.middleware.base import BaseHTTPMiddleware
import logging

logging.basicConfig(level=logging.INFO)

class LogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        logging.info(f"📡 {request.method} {request.url}")
        response = await call_next(request)
        return response

app.add_middleware(LogMiddleware)

# ========== ENDPOINTS BÁSICOS ==========
@app.get("/")
def root():
    return {"message": "Proyecto VS API funcionando", "status": "ok"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "database": "connected"}

# ========== RUTAS DE LA API ==========
from .routers import videos
app.include_router(videos.router)

# ========== MANEJO DE ERRORES GLOBAL (opcional) ==========
from fastapi import Request
from fastapi.responses import JSONResponse

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logging.error(f"Error no controlado: {exc}")
    return JSONResponse(
        status_code=500,
        content={"message": "Error interno del servidor", "detail": str(exc)}
    )

# ========== PARA EJECUTAR DIRECTAMENTE (opcional) ==========
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)