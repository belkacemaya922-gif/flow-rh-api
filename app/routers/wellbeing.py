import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database import models
from app.dependencies import get_current_username
from app.schemas.schemas import EmployeeInput, WellbeingOutput
from app.services.wellbeing_service import predict_wellbeing

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/predict", response_model=WellbeingOutput)
def wellbeing_predict(
    employee: EmployeeInput,
    username: str = Depends(get_current_username),
    db: Session = Depends(get_db)
):
    try:
        data   = employee.model_dump()
        result = predict_wellbeing(data)
    except KeyError as e:
        logger.error(f"Donnée manquante : {e}")
        raise HTTPException(status_code=422, detail=f"Donnée manquante : {e}")
    except Exception as e:
        logger.exception(f"Erreur calcul bien-être : {e}")
        raise HTTPException(status_code=500, detail="Erreur interne.")

    # Sauvegarde BDD (manquait dans la version d'origine)
    try:
        wb_db = models.WellbeingPrediction(
            username        = username,
            age             = employee.Age,
            department      = employee.Department,
            job_role        = employee.JobRole,
            wellbeing_score = result["wellbeing_score"],
            wellbeing_level = result["wellbeing_level"],
            alert           = result["alert"]
        )
        db.add(wb_db)
        db.commit()
    except Exception as e:
        logger.error(f"Erreur sauvegarde wellbeing : {e}")
        db.rollback()

    return result


@router.get("/dimensions")
def get_dimensions():
    return {
        "dimensions": [
            {"nom": "Satisfaction professionnelle", "points_max": 25},
            {"nom": "Équilibre vie pro/perso",      "points_max": 25},
            {"nom": "Stabilité professionnelle",    "points_max": 25},
            {"nom": "Rémunération",                 "points_max": 25}
        ]
    }
