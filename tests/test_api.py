"""
Tests d'intégration de l'API FlowRH.
Exécuter : pytest tests/ -v
"""

import os
import uuid
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_attrition.db"
os.environ["SECRET_KEY"]   = "test-secret-key-for-pytest-only"

from main import app  # noqa: E402

client = TestClient(app)


# ─── FIXTURES ───────────────────────────────────────────────────

SAMPLE_EMPLOYEE = {
    "Age": 35, "DailyRate": 800, "DistanceFromHome": 5, "Education": 3,
    "EnvironmentSatisfaction": 3, "Gender": "Male", "HourlyRate": 65,
    "JobInvolvement": 3, "JobLevel": 2, "JobSatisfaction": 3,
    "MonthlyIncome": 5000, "MonthlyRate": 14000, "NumCompaniesWorked": 2,
    "OverTime": "No", "PercentSalaryHike": 14, "PerformanceRating": 3,
    "RelationshipSatisfaction": 3, "StockOptionLevel": 1,
    "TotalWorkingYears": 8, "TrainingTimesLastYear": 3, "WorkLifeBalance": 3,
    "YearsAtCompany": 4, "YearsInCurrentRole": 2, "YearsSinceLastPromotion": 1,
    "YearsWithCurrManager": 2, "BusinessTravel": "Travel_Rarely",
    "Department": "Research & Development", "EducationField": "Life Sciences",
    "JobRole": "Research Scientist", "MaritalStatus": "Married",
}

HIGH_RISK_EMPLOYEE = {
    **SAMPLE_EMPLOYEE,
    "Age": 22, "MonthlyIncome": 1500, "JobLevel": 1,
    "OverTime": "Yes", "JobSatisfaction": 1, "WorkLifeBalance": 1,
    "EnvironmentSatisfaction": 1, "RelationshipSatisfaction": 1,
    "JobInvolvement": 1, "YearsAtCompany": 1, "DistanceFromHome": 30,
    "MaritalStatus": "Single", "JobRole": "Sales Representative",
    "Department": "Sales", "BusinessTravel": "Travel_Frequently",
}


def _unique_user():
    """Génère un username + email uniques pour chaque test."""
    uid = uuid.uuid4().hex[:8]
    return f"u_{uid}", f"u_{uid}@test.com"


@pytest.fixture(scope="module")
def auth_token():
    username, email = _unique_user()
    r = client.post("/auth/register", json={
        "username": username,
        "email":    email,
        "password": "password123",
    })
    assert r.status_code == 201, r.text
    return r.json()["access_token"], username


# ─── TESTS SANTÉ ────────────────────────────────────────────────

def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert "version" in r.json()


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


# ─── TESTS AUTH ─────────────────────────────────────────────────

def test_register_and_login():
    username, email = _unique_user()
    r = client.post("/auth/register", json={
        "username": username, "email": email, "password": "password123",
    })
    assert r.status_code == 201

    r = client.post("/auth/login", data={"username": username, "password": "password123"})
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"


def test_register_duplicate_username():
    username, email = _unique_user()
    payload = {"username": username, "email": email, "password": "password123"}
    r1 = client.post("/auth/register", json=payload)
    r2 = client.post("/auth/register", json=payload)
    assert r1.status_code == 201
    assert r2.status_code == 400
    assert "utilisateur" in r2.json()["detail"].lower()


def test_register_duplicate_email():
    """BUG FIX : même email, username différent → doit être rejeté (400)."""
    _, email = _unique_user()
    u1 = f"u_{uuid.uuid4().hex[:8]}"
    u2 = f"u_{uuid.uuid4().hex[:8]}"

    r1 = client.post("/auth/register", json={"username": u1, "email": email, "password": "pass1234"})
    r2 = client.post("/auth/register", json={"username": u2, "email": email, "password": "pass1234"})
    assert r1.status_code == 201
    assert r2.status_code == 400
    assert "email" in r2.json()["detail"].lower()


def test_login_wrong_password():
    username, email = _unique_user()
    client.post("/auth/register", json={"username": username, "email": email, "password": "pass1234"})
    r = client.post("/auth/login", data={"username": username, "password": "MAUVAIS"})
    assert r.status_code == 401


def test_register_password_too_short():
    r = client.post("/auth/register", json={
        "username": "u_shortpw", "email": "short@test.com", "password": "abc12",
    })
    assert r.status_code == 422


def test_register_invalid_username_chars():
    r = client.post("/auth/register", json={
        "username": "bad user!", "email": "bad@test.com", "password": "password123",
    })
    assert r.status_code == 422


def test_register_invalid_email():
    r = client.post("/auth/register", json={
        "username": "u_bademail", "email": "not-an-email", "password": "password123",
    })
    assert r.status_code == 422


def test_get_me(auth_token):
    """Nouvel endpoint : GET /auth/me retourne le profil de l'utilisateur connecté."""
    token, username = auth_token
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert data["username"] == username
    assert "@" in data["email"]
    assert "created_at" in data


def test_get_me_unauthorized():
    r = client.get("/auth/me")
    assert r.status_code == 401


# ─── TESTS PRÉDICTION ───────────────────────────────────────────

def test_predict_unauthorized():
    r = client.post("/attrition/predict", json=SAMPLE_EMPLOYEE)
    assert r.status_code == 401


def test_predict_invalid_token():
    r = client.post(
        "/attrition/predict",
        headers={"Authorization": "Bearer fake-token"},
        json=SAMPLE_EMPLOYEE,
    )
    assert r.status_code == 401


def test_predict_attrition_low_risk(auth_token):
    token, _ = auth_token
    r = client.post(
        "/attrition/predict",
        headers={"Authorization": f"Bearer {token}"},
        json=SAMPLE_EMPLOYEE,
    )
    assert r.status_code == 200
    data = r.json()
    assert 0 <= data["attrition_probability"] <= 1
    assert data["attrition_risk"] in ("Faible", "Moyen", "Élevé")
    assert isinstance(data["prediction"], bool)
    assert "message" in data


def test_predict_attrition_high_risk_differs(auth_token):
    """Régression bug RelativeSalary : profil à risque > profil stable."""
    token, _ = auth_token
    r_low  = client.post("/attrition/predict",
                         headers={"Authorization": f"Bearer {token}"},
                         json=SAMPLE_EMPLOYEE)
    r_high = client.post("/attrition/predict",
                         headers={"Authorization": f"Bearer {token}"},
                         json=HIGH_RISK_EMPLOYEE)
    p_low  = r_low.json()["attrition_probability"]
    p_high = r_high.json()["attrition_probability"]
    assert p_high > p_low, (
        f"Le cas haut risque ({p_high}) devrait être > faible risque ({p_low})."
    )


def test_predict_invalid_department(auth_token):
    token, _ = auth_token
    r = client.post("/attrition/predict",
                    headers={"Authorization": f"Bearer {token}"},
                    json={**SAMPLE_EMPLOYEE, "Department": "Marketing"})
    assert r.status_code == 422


def test_predict_invalid_age(auth_token):
    token, _ = auth_token
    r = client.post("/attrition/predict",
                    headers={"Authorization": f"Bearer {token}"},
                    json={**SAMPLE_EMPLOYEE, "Age": 15})
    assert r.status_code == 422


# ─── TESTS EXPLICABILITÉ ────────────────────────────────────────

def test_explain_attrition(auth_token):
    token, _ = auth_token
    r = client.post("/attrition/explain",
                    headers={"Authorization": f"Bearer {token}"},
                    json=SAMPLE_EMPLOYEE)
    assert r.status_code == 200
    data = r.json()
    assert "attrition_probability" in data
    assert "aggravating_factors" in data
    assert "protective_factors" in data
    assert len(data["aggravating_factors"]) <= 5
    assert len(data["protective_factors"]) <= 5
    assert "explanation_note" in data
    for f in data["aggravating_factors"] + data["protective_factors"]:
        assert "feature" in f
        assert "label" in f
        assert "contribution" in f
        assert "relative_weight" in f


def test_explain_top_n(auth_token):
    token, _ = auth_token
    r = client.post("/attrition/explain?top_n=3",
                    headers={"Authorization": f"Bearer {token}"},
                    json=SAMPLE_EMPLOYEE)
    assert r.status_code == 200
    data = r.json()
    assert len(data["aggravating_factors"]) <= 3
    assert len(data["protective_factors"]) <= 3


def test_explain_top_n_invalid(auth_token):
    token, _ = auth_token
    r = client.post("/attrition/explain?top_n=0",
                    headers={"Authorization": f"Bearer {token}"},
                    json=SAMPLE_EMPLOYEE)
    assert r.status_code == 422


def test_explain_unauthorized():
    r = client.post("/attrition/explain", json=SAMPLE_EMPLOYEE)
    assert r.status_code == 401


# ─── TESTS HISTORIQUE ───────────────────────────────────────────

def test_history(auth_token):
    token, _ = auth_token
    client.post("/attrition/predict",
                headers={"Authorization": f"Bearer {token}"},
                json=SAMPLE_EMPLOYEE)
    r = client.get("/attrition/history",
                   headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1
    assert "total_pages" in data
    assert isinstance(data["predictions"], list)


def test_history_pagination_invalid(auth_token):
    token, _ = auth_token
    r = client.get("/attrition/history?page=0&limit=10",
                   headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 422   # Query ge=1 → FastAPI retourne 422


def test_delete_history(auth_token):
    """
    DELETE /attrition/history/{id} — vérifie que la prédiction est bien supprimée.
    """
    token, _ = auth_token
    h = {"Authorization": f"Bearer {token}"}

    # Créer une prédiction
    client.post("/attrition/predict", headers=h, json=SAMPLE_EMPLOYEE)
    history = client.get("/attrition/history", headers=h).json()
    assert history["total"] >= 1

    pred_id = history["predictions"][0]["id"]
    total_before = history["total"]

    # Supprimer
    r_del = client.delete(f"/attrition/history/{pred_id}", headers=h)
    assert r_del.status_code == 204

    # Vérifier la suppression
    total_after = client.get("/attrition/history", headers=h).json()["total"]
    assert total_after == total_before - 1


def test_delete_history_not_found(auth_token):
    """Suppression d'un ID inexistant → 404."""
    token, _ = auth_token
    r = client.delete("/attrition/history/999999",
                      headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 404


def test_delete_history_wrong_user(auth_token):
    """Un utilisateur ne peut pas supprimer les prédictions d'un autre → 404."""
    token1, _ = auth_token

    # Créer une prédiction avec token1
    h1 = {"Authorization": f"Bearer {token1}"}
    client.post("/attrition/predict", headers=h1, json=SAMPLE_EMPLOYEE)
    pred_id = client.get("/attrition/history", headers=h1).json()["predictions"][0]["id"]

    # Tenter de supprimer avec un autre utilisateur
    u2, e2 = _unique_user()
    r = client.post("/auth/register", json={"username": u2, "email": e2, "password": "pass1234"})
    token2 = r.json()["access_token"]
    h2 = {"Authorization": f"Bearer {token2}"}

    r_del = client.delete(f"/attrition/history/{pred_id}", headers=h2)
    assert r_del.status_code == 404


# ─── TESTS STATISTIQUES ─────────────────────────────────────────

def test_stats_empty():
    """Un nouvel utilisateur sans prédictions doit retourner total=0."""
    u, e = _unique_user()
    r = client.post("/auth/register", json={"username": u, "email": e, "password": "pass1234"})
    token = r.json()["access_token"]
    r = client.get("/attrition/stats", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["total"] == 0


def test_stats(auth_token):
    """Nouvel endpoint GET /attrition/stats retourne des agrégats corrects."""
    token, _ = auth_token
    h = {"Authorization": f"Bearer {token}"}

    client.post("/attrition/predict", headers=h, json=SAMPLE_EMPLOYEE)
    r = client.get("/attrition/stats", headers=h)
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1
    assert "by_risk" in data
    assert "avg_probability" in data
    assert "by_department" in data
    assert "high_risk_count" in data
    assert data["avg_probability"] is not None
    total_by_risk = sum(data["by_risk"].values())
    assert total_by_risk == data["total"]


# ─── TESTS PDF ──────────────────────────────────────────────────

def test_predict_pdf(auth_token):
    token, _ = auth_token
    r = client.post("/attrition/predict/pdf",
                    headers={"Authorization": f"Bearer {token}"},
                    json=SAMPLE_EMPLOYEE)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert len(r.content) > 1000


def test_predict_pdf_persists_to_db(auth_token):
    """Régression : /predict/pdf doit sauvegarder en BDD (cohérence historique)."""
    token, _ = auth_token
    h = {"Authorization": f"Bearer {token}"}

    before = client.get("/attrition/history", headers=h).json()["total"]
    client.post("/attrition/predict/pdf", headers=h, json=SAMPLE_EMPLOYEE)
    after = client.get("/attrition/history", headers=h).json()["total"]
    assert after == before + 1


# ─── TESTS BIEN-ÊTRE ────────────────────────────────────────────

def test_wellbeing_predict(auth_token):
    token, _ = auth_token
    r = client.post("/wellbeing/predict",
                    headers={"Authorization": f"Bearer {token}"},
                    json=SAMPLE_EMPLOYEE)
    assert r.status_code == 200
    data = r.json()
    assert 0 <= data["wellbeing_score"] <= 100
    assert data["wellbeing_level"] in ("Critique", "Faible", "Moyen", "Bon", "Excellent")
    assert "dimensions" in data
    assert "recommandations" in data
    assert len(data["recommandations"]) >= 1


def test_wellbeing_distance_penalizes_score(auth_token):
    """BUG FIX wellbeing : DistanceFromHome=30 doit donner un score inférieur à DistanceFromHome=2."""
    token, _ = auth_token
    h = {"Authorization": f"Bearer {token}"}

    r_near = client.post("/wellbeing/predict", headers=h,
                         json={**SAMPLE_EMPLOYEE, "DistanceFromHome": 2})
    r_far  = client.post("/wellbeing/predict", headers=h,
                         json={**SAMPLE_EMPLOYEE, "DistanceFromHome": 30})
    assert r_near.json()["wellbeing_score"] > r_far.json()["wellbeing_score"]


def test_wellbeing_dimensions():
    r = client.get("/wellbeing/dimensions")
    assert r.status_code == 200
    assert len(r.json()["dimensions"]) == 4
