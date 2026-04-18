from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import videos
from .database import engine, Base

# Crear tablas en la base de datos
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Proyecto VS API", version="1.0.0")

# Configurar CORS para React (importante para desarrollo local)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "https://vs-alpha-seven.vercel.app",
        "https://vs-km08.onrender.com",
        "https://videostreaming.bmat.info",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],  # OPTIONS es clave
    allow_methods=["*"],
    allow_headers=["*"],
    max_age=600,  # Cache para preflight
)
# Incluir routers
app.include_router(videos.router)

@app.get("/")
def root():
    return {"message": "Proyecto VS API funcionando"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}
