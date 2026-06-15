"""
Service de prédiction de l'attrition.
"""
import joblib
import numpy as np
import pandas as pd
from pathlib import Path

# ─── CHEMINS ────────────────────────────────────────────────────
BASE_DIR        = Path(__file__).resolve().parent.parent.parent
MODEL_PATH      = BASE_DIR / "ml_models" / "modele_attrition_final.pkl"
SCALER_PATH     = BASE_DIR / "ml_models" / "scaler_final.pkl"
SALARY_AVG_PATH = BASE_DIR / "ml_models" / "salary_avg_by_joblevel.pkl"

# ─── CHARGEMENT ─────────────────────────────────────────────────
model            = joblib.load(MODEL_PATH)
scaler           = joblib.load(SCALER_PATH)
salary_avg       = joblib.load(SALARY_AVG_PATH)
FEATURE_ORDER    = list(scaler.feature_names_in_)

THRESHOLD = 0.4


def preprocess(data: dict) -> pd.DataFrame:
    """Prétraite les données employé pour la prédiction."""
    data = dict(data)

    data["OverTime"] = 1 if data["OverTime"] == "Yes"  else 0
    data["Gender"]   = 1 if data["Gender"]   == "Male" else 0

    satisfaction_cols = [
        "EnvironmentSatisfaction", "JobInvolvement",
        "JobSatisfaction", "RelationshipSatisfaction", "WorkLifeBalance"
    ]
    data["TotalSatisfaction"] = float(np.mean([data[c] for c in satisfaction_cols]))

    data["RiskScore"] = (
        (data["OverTime"] * 2) +
        (5 - data["JobSatisfaction"]) +
        (5 - data["WorkLifeBalance"])
    )

    job_level = data["JobLevel"]
    avg_for_level = salary_avg.get(job_level)
    if avg_for_level is None or avg_for_level == 0:
        avg_for_level = float(np.mean(list(salary_avg.values())))
    data["RelativeSalary"] = data["MonthlyIncome"] / avg_for_level

    business_travel = data.pop("BusinessTravel")
    department      = data.pop("Department")
    education_field = data.pop("EducationField")
    job_role        = data.pop("JobRole")
    marital_status  = data.pop("MaritalStatus")

    data["BusinessTravel_Travel_Frequently"] = 1 if business_travel == "Travel_Frequently" else 0
    data["BusinessTravel_Travel_Rarely"]     = 1 if business_travel == "Travel_Rarely"     else 0

    data["Department_Research & Development"] = 1 if department == "Research & Development" else 0
    data["Department_Sales"]                  = 1 if department == "Sales"                  else 0

    data["EducationField_Life Sciences"]    = 1 if education_field == "Life Sciences"    else 0
    data["EducationField_Marketing"]        = 1 if education_field == "Marketing"        else 0
    data["EducationField_Medical"]          = 1 if education_field == "Medical"          else 0
    data["EducationField_Other"]            = 1 if education_field == "Other"            else 0
    data["EducationField_Technical Degree"] = 1 if education_field == "Technical Degree" else 0

    data["JobRole_Human Resources"]        = 1 if job_role == "Human Resources"        else 0
    data["JobRole_Laboratory Technician"]  = 1 if job_role == "Laboratory Technician"  else 0
    data["JobRole_Manager"]                = 1 if job_role == "Manager"                else 0
    data["JobRole_Manufacturing Director"] = 1 if job_role == "Manufacturing Director" else 0
    data["JobRole_Research Director"]      = 1 if job_role == "Research Director"      else 0
    data["JobRole_Research Scientist"]     = 1 if job_role == "Research Scientist"     else 0
    data["JobRole_Sales Executive"]        = 1 if job_role == "Sales Executive"        else 0
    data["JobRole_Sales Representative"]   = 1 if job_role == "Sales Representative"   else 0

    data["MaritalStatus_Married"] = 1 if marital_status == "Married" else 0
    data["MaritalStatus_Single"]  = 1 if marital_status == "Single"  else 0

    df = pd.DataFrame([data])[FEATURE_ORDER]
    return df


def predict_attrition(data: dict) -> dict:
    """Prédit le risque d'attrition d'un employé."""
    df          = preprocess(data)
    df_scaled   = scaler.transform(df)
    probability = float(model.predict_proba(df_scaled)[0][1])
    prediction  = probability >= THRESHOLD

    if probability < 0.30:
        risk    = "Faible"
        message = "L'employé présente peu de risque de départ."
    elif probability < 0.60:
        risk    = "Moyen"
        message = "Surveiller cet employé et planifier un entretien."
    else:
        risk    = "Élevé"
        message = "Action urgente recommandée : entretien de rétention."

    return {
        "attrition_probability": round(probability, 3),
        "attrition_risk":        risk,
        "prediction":            bool(prediction),
        "message":               message,
    }




# ─── LIBELLÉS HUMANISÉS ─────────────────────────────────────────
FEATURE_LABELS = {
    "Age": "Âge",
    "DailyRate": "Taux journalier",
    "DistanceFromHome": "Distance domicile-travail",
    "Education": "Niveau d'études",
    "EnvironmentSatisfaction": "Satisfaction environnement",
    "Gender": "Genre",
    "HourlyRate": "Taux horaire",
    "JobInvolvement": "Implication au poste",
    "JobLevel": "Niveau hiérarchique",
    "JobSatisfaction": "Satisfaction au poste",
    "MonthlyIncome": "Salaire mensuel",
    "MonthlyRate": "Taux mensuel",
    "NumCompaniesWorked": "Nombre d'employeurs précédents",
    "OverTime": "Heures supplémentaires",
    "PercentSalaryHike": "Augmentation salariale",
    "PerformanceRating": "Évaluation de performance",
    "RelationshipSatisfaction": "Satisfaction relations équipe",
    "StockOptionLevel": "Niveau de stock-options",
    "TotalWorkingYears": "Années d'expérience totales",
    "TrainingTimesLastYear": "Formations sur 1 an",
    "WorkLifeBalance": "Équilibre vie pro/perso",
    "YearsAtCompany": "Ancienneté dans l'entreprise",
    "YearsInCurrentRole": "Ancienneté au poste actuel",
    "YearsSinceLastPromotion": "Années depuis dernière promotion",
    "YearsWithCurrManager": "Années avec manager actuel",
    "TotalSatisfaction": "Satisfaction globale",
    "RiskScore": "Score de risque composite",
    "RelativeSalary": "Salaire relatif aux pairs",
    "BusinessTravel_Travel_Frequently": "Déplacements fréquents",
    "BusinessTravel_Travel_Rarely":     "Déplacements occasionnels",
    "Department_Research & Development": "Département R&D",
    "Department_Sales":                  "Département Commercial",
    "EducationField_Life Sciences":    "Formation Sciences",
    "EducationField_Marketing":        "Formation Marketing",
    "EducationField_Medical":          "Formation Médicale",
    "EducationField_Other":            "Formation Autre",
    "EducationField_Technical Degree": "Formation Technique",
    "JobRole_Human Resources":        "Poste RH",
    "JobRole_Laboratory Technician":  "Poste Technicien labo",
    "JobRole_Manager":                "Poste Manager",
    "JobRole_Manufacturing Director": "Poste Directeur production",
    "JobRole_Research Director":      "Poste Directeur R&D",
    "JobRole_Research Scientist":     "Poste Chercheur",
    "JobRole_Sales Executive":        "Poste Cadre commercial",
    "JobRole_Sales Representative":   "Poste Commercial terrain",
    "MaritalStatus_Married": "Statut marié(e)",
    "MaritalStatus_Single":  "Statut célibataire",
}


def explain_attrition(data: dict, top_n: int = 5) -> dict:
    """
    Explique une prédiction d'attrition en identifiant les facteurs
    les plus contributifs (aggravants et protecteurs).

    Méthode : pour une régression logistique, la contribution de chaque
    variable au score logit est exactement coef_i * X_i_scaled.
    On trie par contribution absolue pour identifier les facteurs
    les plus influents sur cette prédiction.

    Args:
        data  : caractéristiques de l'employé
        top_n : nombre de facteurs à retourner par catégorie
    """
    df          = preprocess(data)
    df_scaled   = scaler.transform(df)
    probability = float(model.predict_proba(df_scaled)[0][1])

    if probability < 0.30:
        risk = "Faible"
    elif probability < 0.60:
        risk = "Moyen"
    else:
        risk = "Élevé"

    # Contribution de chaque variable au score logit : coef_i * X_i_scaled
    coefs           = model.coef_[0]
    x_scaled_values = df_scaled[0]
    contributions   = coefs * x_scaled_values

    total_abs = float(np.sum(np.abs(contributions))) or 1.0

    factors = []
    for feature_name, contrib, raw_value in zip(
        FEATURE_ORDER, contributions, df.iloc[0].values
    ):
        factors.append({
            "feature":         feature_name,
            "label":           FEATURE_LABELS.get(feature_name, feature_name),
            "contribution":    round(float(contrib), 4),
            "relative_weight": round(float(abs(contrib)) / total_abs * 100, 2),
            "raw_value":       float(raw_value),
            "is_aggravating":  contrib > 0,
        })

    aggravating = sorted(
        [f for f in factors if f["is_aggravating"]],
        key=lambda x: x["relative_weight"], reverse=True
    )[:top_n]

    protective = sorted(
        [f for f in factors if not f["is_aggravating"]],
        key=lambda x: x["relative_weight"], reverse=True
    )[:top_n]

    return {
        "attrition_probability": round(probability, 3),
        "attrition_risk":        risk,
        "aggravating_factors":   aggravating,
        "protective_factors":    protective,
        "explanation_note": (
            "Les facteurs sont triés par poids relatif dans la décision. "
            "Un facteur aggravant augmente le risque de départ ; "
            "un facteur protecteur le diminue."
        ),
    }
