import os
import logging
from pathlib import Path

# ─── CHARGEMENT DU .env ─────────────────────────────────────────
# Lit le fichier .env situé à la racine du projet et place chaque
# variable dans os.environ. Pas besoin de python-dotenv : on le fait
# nous-mêmes, c'est plus simple et sans dépendance supplémentaire.
def _load_dotenv():
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        # Ne pas écraser une variable déjà définie dans le système
        os.environ.setdefault(key, value)

_load_dotenv()

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.database.database import engine
from app.database import models
from app.routers import auth, attrition, wellbeing

# ─── LOGGING ────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s",
    handlers=[
        logging.FileHandler("api.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# ─── CRÉATION DES TABLES ────────────────────────────────────────
models.Base.metadata.create_all(bind=engine)

# ─── APPLICATION ────────────────────────────────────────────────
app = FastAPI(
    title="FlowRH — API People Analytics",
    description="API de prédiction d'attrition et d'évaluation du bien-être des collaborateurs.",
    version="1.0.0",
)

# ─── CORS ───────────────────────────────────────────────────────
# Origines autorisées depuis la variable CORS_ORIGINS du .env
cors_origins = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── FICHIERS STATIQUES ─────────────────────────────────────────
app.mount("/static", StaticFiles(directory="static"), name="static")

# ─── ROUTERS ────────────────────────────────────────────────────
app.include_router(auth.router,      prefix="/auth",      tags=["Authentification"])
app.include_router(attrition.router, prefix="/attrition", tags=["Attrition"])
app.include_router(wellbeing.router, prefix="/wellbeing", tags=["Bien-être"])


@app.get("/", tags=["Accueil"])
def root():
    return {
        "message": "FlowRH — Plateforme de prédiction RH",
        "version": "1.0.0",
        "docs": "/docs",
        "dashboard": "/static/dashboard.html",
        "health": "/health",
    }


@app.get("/health", tags=["Accueil"])
def health():
    return {"status": "ok"}
