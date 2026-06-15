# API Attrition & Bien-être des Employés

API FastAPI pour la prédiction de l'attrition et l'évaluation du bien-être des employés à partir du dataset IBM HR.

## 🚀 Démarrage rapide

```bash
# 1. Installer les dépendances
pip install -r requirements.txt

# 2. (Re-)entraîner le modèle pour générer les fichiers .pkl
python ml_models/train.py

# 3. Configurer l'environnement
cp .env.example .env
# Éditer .env et générer une vraie SECRET_KEY :
python -c "import secrets; print(secrets.token_urlsafe(64))"

# 4. Lancer l'API
uvicorn main:app --reload

# 5. Tester
pytest tests/ -v
```

Documentation interactive : http://localhost:8000/docs
Dashboard : http://localhost:8000/static/dashboard.html

## 📁 Structure

```
ml_attrition_api/
├── app/
│   ├── database/      # SQLAlchemy : connexion + modèles
│   ├── routers/       # auth, attrition, wellbeing
│   ├── schemas/       # Pydantic : validation entrée/sortie
│   └── services/      # logique métier (ML, JWT, PDF)
├── ml_models/         # train.py + .pkl générés
├── static/            # dashboard.html
├── tests/             # pytest
├── main.py            # point d'entrée FastAPI
└── requirements.txt
```

## 🐛 Bugs corrigés par rapport à la version d'origine

| # | Sévérité | Bug | Correction |
|---|----------|-----|------------|
| 1 | 🔴 Critique | `RelativeSalary` calculé différemment entre `train.py` (`/ moyenne_par_JobLevel`) et `attrition_service.py` (`/ JobLevel`) → toutes les prédictions renvoyaient 0.0 | `train.py` sauvegarde maintenant `salary_avg_by_joblevel.pkl`, utilisé à l'identique dans le service |
| 2 | 🔴 PDF | `ROWBACKGROUNDS` placé **après** `BACKGROUND` dans le TableStyle ReportLab → la couleur du niveau de risque (rouge/orange/vert) était écrasée par le fond zébré bleu | `ROWBACKGROUNDS` placé **avant** dans les deux tableaux du PDF (cf. capture before/after) |
| 3 | 🟠 | Lien `/static/dashboard.html` cassé (fichier réel : `dashboard (2).html`) | Renommé en `dashboard.html` |
| 4 | 🟠 Sécurité | Mots de passe hashés en SHA-256 (non salé) | Remplacé par bcrypt (utilisé directement, pas via passlib pour éviter le bug de compatibilité bcrypt>=4.1) |
| 5 | 🟠 Sécurité | `SECRET_KEY` en dur dans le code | Lue depuis `os.getenv("SECRET_KEY")` |
| 6 | 🟡 | `datetime.utcnow()` déprécié en Python 3.12+ | Remplacé par `datetime.now(timezone.utc)` |
| 7 | 🟡 Sécurité | CORS `allow_origins=["*"]` + `allow_credentials=True` | Liste explicite configurable via `CORS_ORIGINS` |
| 8 | 🟡 | `EmployeeInput` n'avait aucune validation sur Department / EducationField / JobRole → catégories inconnues acceptées silencieusement | Validation par `Literal[...]` dans Pydantic |
| 9 | 🟡 | Limites du schéma incohérentes avec le dataset (Age 18-65 vs 18-60 réel, etc.) | Limites alignées sur le dataset IBM HR |
| 10 | 🟡 | `/wellbeing/predict` ne persistait rien en BDD | Nouvelle table `wellbeing_predictions` + sauvegarde |
| 11 | 🟡 | `/attrition/predict/pdf` ne persistait pas non plus → historique incohérent | Factorisé via `_predict_and_save()` |
| 12 | 🟡 | `username` accepté avec n'importe quels caractères (espaces, ponctuation) | Pattern `^[A-Za-z0-9_-]+$` + min 3 / max 50 |
| 13 | 🟡 | `password` max 128 mais bcrypt tronque silencieusement à 72 octets | Min 8 / max 72 + troncature explicite |
| 14 | 🟡 | `tests/test_api.py` vide (0 octet) | 20 tests pytest dont régressions des bugs n°1 et n°11 |
| 15 | 🟢 | Fichiers parasites `bool`, `str`, dossiers `- Copie/` | Supprimés |
| 16 | 🟢 | Logging incohérent (seul `attrition.py` loggait) | `auth.py` et `wellbeing.py` loggent aussi |
| 17 | 🟢 | `/auth/login` révélait l'existence de l'utilisateur (messages d'erreur différents) | Message uniforme "Identifiants invalides" |
| 18 | 🟢 | Pas d'endpoint de healthcheck | Ajout de `GET /health` |
| 19 | 🟢 | `get_current_username` dupliqué dans `attrition.py` et `wellbeing.py` | Factorisé dans `app/dependencies.py` |
| 20 | 🟢 | Style : 10 violations PEP8 (E701, `if x: y = z`) dans `wellbeing_service.py` | Réécrit ; ruff et pyflakes : 0 erreur |
| 21 | 🟢 | Pydantic `class Config` déprécié en v2 | Remplacé par `ConfigDict` |

## 🔐 Endpoints

| Méthode | URL | Auth | Description |
|---------|-----|------|-------------|
| GET    | `/`                       | -   | Page d'accueil |
| GET    | `/health`                 | -   | Healthcheck |
| POST   | `/auth/register`          | -   | Inscription |
| POST   | `/auth/login`             | -   | Connexion (OAuth2 form) |
| POST   | `/attrition/predict`      | JWT | Prédiction d'attrition |
| POST   | `/attrition/predict/pdf`  | JWT | Idem + rapport PDF |
| GET    | `/attrition/history`      | JWT | Historique paginé |
| POST   | `/wellbeing/predict`      | JWT | Score de bien-être |
| GET    | `/wellbeing/dimensions`   | -   | Liste des 4 dimensions |
