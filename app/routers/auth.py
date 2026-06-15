import logging
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.dependencies import get_current_username
from app.schemas.schemas import UserCreate, Token
from app.services.auth_service import (
    create_user, get_user, get_user_by_email,
    verify_password, create_access_token,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """Inscription d'un nouvel utilisateur."""
    # BUG FIX : vérification de l'unicité du username ET de l'email
    if get_user(db, user.username):
        logger.warning(f"Tentative d'inscription avec username existant : {user.username}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nom d'utilisateur déjà pris."
        )
    if get_user_by_email(db, user.email):
        logger.warning(f"Tentative d'inscription avec email existant : {user.email}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cette adresse email est déjà utilisée."
        )
    try:
        create_user(db, user.username, user.email, user.password)
    except Exception as e:
        logger.error(f"Erreur création utilisateur : {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la création du compte."
        )

    token = create_access_token({"sub": user.username})
    logger.info(f"Nouvel utilisateur inscrit : {user.username}")
    return {"access_token": token, "token_type": "bearer"}


@router.post("/login", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Connexion — retourne un token JWT."""
    db_user = get_user(db, form.username)
    # Message identique pour ne pas révéler l'existence du compte.
    if not db_user or not verify_password(form.password, db_user.hashed_password):
        logger.warning(f"Échec de connexion pour : {form.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants invalides."
        )

    token = create_access_token({"sub": form.username})
    logger.info(f"Connexion réussie : {form.username}")
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me")
def get_me(
    username: str = Depends(get_current_username),
    db: Session = Depends(get_db),
):
    """Retourne le profil de l'utilisateur actuellement connecté."""
    user = get_user(db, username)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    return {
        "username":   user.username,
        "email":      user.email,
        "is_active":  user.is_active,
        "created_at": user.created_at,
    }
