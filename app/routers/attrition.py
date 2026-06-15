import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.database import get_db
from app.database import models
from app.dependencies import get_current_username
from app.schemas.schemas import EmployeeInput, PredictionOutput, ExplainOutput
from app.services.attrition_service import predict_attrition, explain_attrition
from app.services.pdf_service import generate_pdf_report

router = APIRouter()
logger = logging.getLogger(__name__)


def _predict_and_save(
    employee: EmployeeInput,
    username: str,
    db: Session,
) -> dict:
    """Prédit puis sauvegarde en BDD. Lève HTTPException si erreur ML."""
    try:
        data   = employee.model_dump()
        result = predict_attrition(data.copy())
    except ValueError as e:
        logger.error(f"Données invalides : {e}")
        raise HTTPException(status_code=422, detail=f"Données invalides : {e}")
    except KeyError as e:
        logger.error(f"Colonne manquante : {e}")
        raise HTTPException(status_code=422, detail=f"Colonne manquante : {e}")
    except Exception as e:
        logger.exception(f"Erreur prédiction : {e}")
        raise HTTPException(status_code=500, detail="Erreur interne du modèle ML.")

    # Sauvegarde best-effort : ne bloque pas la réponse si la BDD est KO
    try:
        prediction_db = models.Prediction(
            username              = username,
            age                   = employee.Age,
            department            = employee.Department,
            job_role              = employee.JobRole,
            monthly_income        = employee.MonthlyIncome,
            overtime              = employee.OverTime == "Yes",
            job_satisfaction      = employee.JobSatisfaction,
            work_life_balance     = employee.WorkLifeBalance,
            attrition_probability = result["attrition_probability"],
            attrition_risk        = result["attrition_risk"],
            prediction            = result["prediction"],
        )
        db.add(prediction_db)
        db.commit()
    except Exception as e:
        logger.error(f"Erreur sauvegarde BDD : {e}")
        db.rollback()

    return result


# ─── PRÉDICTION ─────────────────────────────────────────────────

@router.post("/predict", response_model=PredictionOutput)
def predict(
    employee: EmployeeInput,
    username: str = Depends(get_current_username),
    db: Session = Depends(get_db),
):
    """Prédit le risque d'attrition d'un employé."""
    return _predict_and_save(employee, username, db)


@router.post("/predict/pdf")
def predict_pdf(
    employee: EmployeeInput,
    username: str = Depends(get_current_username),
    db: Session = Depends(get_db),
):
    """Prédiction + rapport PDF téléchargeable."""
    result = _predict_and_save(employee, username, db)

    try:
        pdf_bytes = generate_pdf_report(result, employee.model_dump(), username)
    except Exception as e:
        logger.exception(f"Erreur génération PDF : {e}")
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la génération du PDF.",
        )

    return Response(
        content    = pdf_bytes,
        media_type = "application/pdf",
        headers    = {
            "Content-Disposition": "attachment; filename=rapport_attrition.pdf"
        },
    )


# ─── EXPLICABILITÉ ──────────────────────────────────────────────

@router.post("/explain", response_model=ExplainOutput)
def explain(
    data: EmployeeInput,
    top_n: int = Query(
        default=5, ge=1, le=10,
        description="Nombre de facteurs aggravants/protecteurs à retourner (1–10)."
    ),
    current_user: str = Depends(get_current_username),
):
    """
    Explique une prédiction d'attrition en identifiant les facteurs
    les plus contributifs pour cette décision.

    - **top_n** : nombre de facteurs à retourner par catégorie (défaut : 5, max : 10)
    """
    try:
        result = explain_attrition(data.model_dump(), top_n=top_n)
        logger.info(f"Explication générée pour : {current_user} (top_n={top_n})")
        return result
    except Exception as e:
        logger.exception("Erreur lors de l'explication")
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la génération de l'explication."
        )


# ─── HISTORIQUE ─────────────────────────────────────────────────

@router.get("/history")
def history(
    page:     int = Query(default=1,  ge=1),
    limit:    int = Query(default=10, ge=1, le=100),
    username: str = Depends(get_current_username),
    db:       Session = Depends(get_db),
):
    """Historique paginé des prédictions de l'utilisateur connecté."""
    try:
        base_q = db.query(models.Prediction).filter(
            models.Prediction.username == username
        )
        total  = base_q.count()
        offset = (page - 1) * limit
        predictions = base_q.order_by(
            models.Prediction.created_at.desc()
        ).offset(offset).limit(limit).all()

        return {
            "total":       total,
            "page":        page,
            "limit":       limit,
            "total_pages": (total + limit - 1) // limit if total else 0,
            "predictions": [
                {
                    "id":                    p.id,
                    "age":                   p.age,
                    "department":            p.department,
                    "job_role":              p.job_role,
                    "monthly_income":        p.monthly_income,
                    "attrition_probability": p.attrition_probability,
                    "attrition_risk":        p.attrition_risk,
                    "prediction":            p.prediction,
                    "date":                  p.created_at,
                }
                for p in predictions
            ],
        }
    except Exception as e:
        logger.exception(f"Erreur historique : {e}")
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la récupération de l'historique.",
        )


@router.delete("/history/{prediction_id}", status_code=204)
def delete_prediction(
    prediction_id: int,
    username: str = Depends(get_current_username),
    db: Session = Depends(get_db),
):
    """
    Supprime une prédiction de l'historique.
    Seul le propriétaire peut supprimer ses propres prédictions.
    """
    prediction = db.query(models.Prediction).filter(
        models.Prediction.id       == prediction_id,
        models.Prediction.username == username,
    ).first()

    if not prediction:
        raise HTTPException(
            status_code=404,
            detail="Prédiction introuvable ou vous n'êtes pas autorisé à la supprimer."
        )

    db.delete(prediction)
    db.commit()
    logger.info(f"Prédiction {prediction_id} supprimée par {username}")
    return None


# ─── STATISTIQUES ───────────────────────────────────────────────

@router.get("/stats")
def stats(
    username: str = Depends(get_current_username),
    db: Session = Depends(get_db),
):
    """
    Statistiques agrégées des prédictions de l'utilisateur :
    total, répartition par risque, probabilité moyenne, répartition par département.
    """
    try:
        total = db.query(func.count(models.Prediction.id)).filter(
            models.Prediction.username == username
        ).scalar() or 0

        if total == 0:
            return {
                "total":           0,
                "by_risk":         {},
                "avg_probability": None,
                "by_department":   {},
                "high_risk_count": 0,
            }

        # Répartition par niveau de risque
        risk_rows = db.query(
            models.Prediction.attrition_risk,
            func.count(models.Prediction.id),
        ).filter(
            models.Prediction.username == username
        ).group_by(models.Prediction.attrition_risk).all()

        # Probabilité moyenne
        avg_prob = db.query(
            func.avg(models.Prediction.attrition_probability)
        ).filter(
            models.Prediction.username == username
        ).scalar()

        # Répartition par département
        dept_rows = db.query(
            models.Prediction.department,
            func.count(models.Prediction.id),
        ).filter(
            models.Prediction.username == username
        ).group_by(models.Prediction.department).all()

        by_risk = {r: c for r, c in risk_rows}

        return {
            "total":           total,
            "by_risk":         by_risk,
            "avg_probability": round(float(avg_prob), 3) if avg_prob is not None else None,
            "by_department":   {d: c for d, c in dept_rows},
            "high_risk_count": by_risk.get("Élevé", 0),
        }
    except Exception as e:
        logger.exception(f"Erreur stats : {e}")
        raise HTTPException(status_code=500, detail="Erreur lors du calcul des statistiques.")
