import os
import bcrypt
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.database import models

# ─── CONFIGURATION ──────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    import warnings
    warnings.warn(
        "⚠️  SECRET_KEY non définie dans l'environnement — utilisation d'une "
        "clé de développement. NE PAS UTILISER EN PRODUCTION.",
        RuntimeWarning
    )
    SECRET_KEY = "dev-only-change-me-in-production-2026"

ALGORITHM                   = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))


# ─── MOTS DE PASSE ──────────────────────────────────────────────
def hash_password(password: str) -> str:
    pwd_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        pwd_bytes = plain_password.encode("utf-8")[:72]
        return bcrypt.checkpw(pwd_bytes, hashed_password.encode("utf-8"))
    except Exception:
        return False


# ─── JWT ────────────────────────────────────────────────────────
def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            return None
        return username
    except JWTError:
        return None


# ─── BDD UTILISATEUR ────────────────────────────────────────────
def get_user(db: Session, username: str):
    """Recherche un utilisateur par son nom d'utilisateur."""
    return db.query(models.User).filter(
        models.User.username == username
    ).first()


def get_user_by_email(db: Session, email: str):
    """Recherche un utilisateur par son email (pour vérifier l'unicité)."""
    return db.query(models.User).filter(
        models.User.email == email
    ).first()


def create_user(db: Session, username: str, email: str, password: str):
    hashed = hash_password(password)
    user = models.User(
        username        = username,
        email           = email,
        hashed_password = hashed,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
