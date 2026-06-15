"""
Script d'entraînement du modèle d'attrition.
Exécuter : python ml_models/train.py

CORRECTIF : on sauvegarde train_salary_avg pour que la prédiction
            recalcule RelativeSalary EXACTEMENT comme à l'entraînement.
"""

import pandas as pd
import numpy as np
import joblib
from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score
from imblearn.over_sampling import SMOTE

# ─── CHEMINS ────────────────────────────────────────────────────
BASE_DIR         = Path(__file__).resolve().parent
DATA_PATH        = BASE_DIR / "ibm hr.csv"
MODEL_PATH       = BASE_DIR / "modele_attrition_final.pkl"
SCALER_PATH      = BASE_DIR / "scaler_final.pkl"
SALARY_AVG_PATH  = BASE_DIR / "salary_avg_by_joblevel.pkl"

# ─── 1. CHARGEMENT ──────────────────────────────────────────────
print("Étape 1 — Chargement des données...")
df = pd.read_csv(DATA_PATH)
print(f"  Dataset : {df.shape[0]} lignes, {df.shape[1]} colonnes")

# ─── 2. NETTOYAGE ───────────────────────────────────────────────
print("Étape 2 — Nettoyage...")
cols_to_drop = ["EmployeeCount", "Over18", "StandardHours", "EmployeeNumber"]
df = df.drop(columns=cols_to_drop)

# ─── 3. ENCODAGE ────────────────────────────────────────────────
print("Étape 3 — Encodage...")
df["Attrition"] = df["Attrition"].apply(lambda x: 1 if x == "Yes" else 0)
df["OverTime"]  = df["OverTime"].apply(lambda x:  1 if x == "Yes" else 0)
df["Gender"]    = df["Gender"].apply(lambda x:    1 if x == "Male" else 0)

# Feature Engineering
satisfaction_cols = [
    "EnvironmentSatisfaction", "JobInvolvement",
    "JobSatisfaction", "RelationshipSatisfaction", "WorkLifeBalance"
]
df["TotalSatisfaction"] = df[satisfaction_cols].mean(axis=1)
df["RiskScore"] = (
    (df["OverTime"] * 2) +
    (5 - df["JobSatisfaction"]) +
    (5 - df["WorkLifeBalance"])
)

# Encodage catégoriel
df_final = pd.get_dummies(df, drop_first=True)
print(f"  Colonnes après encodage : {df_final.shape[1]}")

# ─── 4. SPLIT ───────────────────────────────────────────────────
print("Étape 4 — Train/Test Split...")
X = df_final.drop("Attrition", axis=1)
y = df_final["Attrition"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# RelativeSalary calculée sur train uniquement
train_salary_avg = X_train.groupby("JobLevel")["MonthlyIncome"].mean().to_dict()
X_train["RelativeSalary"] = X_train["MonthlyIncome"] / X_train["JobLevel"].map(train_salary_avg)
X_test["RelativeSalary"]  = X_test["MonthlyIncome"]  / X_test["JobLevel"].map(train_salary_avg)

print(f"  Train : {X_train.shape[0]} | Test : {X_test.shape[0]}")
print(f"  Moyennes salariales par JobLevel : {train_salary_avg}")

# ─── 5. SMOTE ───────────────────────────────────────────────────
print("Étape 5 — SMOTE...")
smote = SMOTE(random_state=42)
X_train_sm, y_train_sm = smote.fit_resample(X_train, y_train)
print(f"  Avant : {np.bincount(y_train)}")
print(f"  Après : {np.bincount(y_train_sm)}")

# ─── 6. NORMALISATION ───────────────────────────────────────────
print("Étape 6 — Normalisation...")
scaler = StandardScaler()
X_train_sc = scaler.fit_transform(X_train_sm)
X_test_sc  = scaler.transform(X_test)

# ─── 7. ENTRAÎNEMENT ────────────────────────────────────────────
print("Étape 7 — Entraînement Régression Logistique...")
model = LogisticRegression(max_iter=1000, random_state=42)
model.fit(X_train_sc, y_train_sm)

# ─── 8. ÉVALUATION ──────────────────────────────────────────────
print("\nÉtape 8 — Évaluation (seuil = 0.4)...")
THRESHOLD = 0.4
y_proba = model.predict_proba(X_test_sc)[:, 1]
y_pred  = (y_proba >= THRESHOLD).astype(int)

print(f"  Accuracy : {accuracy_score(y_test, y_pred):.2f}")
print(classification_report(y_test, y_pred))

# ─── 9. SAUVEGARDE ──────────────────────────────────────────────
print("Étape 9 — Sauvegarde...")
joblib.dump(model,            MODEL_PATH)
joblib.dump(scaler,           SCALER_PATH)
joblib.dump(train_salary_avg, SALARY_AVG_PATH)
print(f"  Modèle           → {MODEL_PATH}")
print(f"  Scaler           → {SCALER_PATH}")
print(f"  Moyennes salaire → {SALARY_AVG_PATH}")
print("\n✅ Entraînement terminé !")
