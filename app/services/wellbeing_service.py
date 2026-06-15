"""Service de calcul du score de bien-être des employés."""


def predict_wellbeing(data: dict) -> dict:
    """
    Calcule un score de bien-être sur 100 selon 4 dimensions de 25 pts max.

    Dimensions :
      1. Satisfaction professionnelle  (25 pts)
      2. Équilibre vie pro/perso       (25 pts) — inclut OverTime ET DistanceFromHome
      3. Stabilité professionnelle     (25 pts)
      4. Rémunération                  (25 pts)
    """

    # ── Dimension 1 : Satisfaction (25 pts max) ──────────────────
    # 10 + 8 + 7 = 25 pts max
    satisfaction = (
        (data["JobSatisfaction"]          / 4) * 10 +
        (data["EnvironmentSatisfaction"]  / 4) * 8  +
        (data["RelationshipSatisfaction"] / 4) * 7
    )

    # ── Dimension 2 : Équilibre vie pro/perso (25 pts max) ───────
    # BUG FIX : DistanceFromHome était ignoré alors qu'il est
    # significativement corrélé au bien-être (taux d'attrition +3 pts
    # par tranche de 10 km dans l'analyse exploratoire du dataset IBM HR).
    balance = (data["WorkLifeBalance"] / 4) * 25

    if data["OverTime"] == "Yes":
        balance -= 8          # pénalité heures sup (inchangée)

    distance = data["DistanceFromHome"]
    if distance > 25:
        balance -= 5          # trajet très long (> 25 km)
    elif distance > 15:
        balance -= 3          # trajet long (15–25 km)
    elif distance > 8:
        balance -= 1          # trajet modéré (8–15 km)

    balance = max(balance, 0)

    # ── Dimension 3 : Stabilité professionnelle (25 pts max) ─────
    # 10 + 8 + 7 = 25 pts max
    stabilite = 0

    if data["YearsAtCompany"] >= 5:
        stabilite += 10
    elif data["YearsAtCompany"] >= 2:
        stabilite += 5

    if data["YearsSinceLastPromotion"] <= 2:
        stabilite += 8
    elif data["YearsSinceLastPromotion"] <= 4:
        stabilite += 4

    if data["JobLevel"] >= 3:
        stabilite += 7
    elif data["JobLevel"] >= 2:
        stabilite += 4

    # ── Dimension 4 : Rémunération (25 pts max) ──────────────────
    income = data["MonthlyIncome"]
    if income >= 15000:
        remuneration = 25
    elif income >= 10000:
        remuneration = 20
    elif income >= 7000:
        remuneration = 15
    elif income >= 4000:
        remuneration = 10
    else:
        remuneration = 5

    # ── Score global ─────────────────────────────────────────────
    total = satisfaction + balance + stabilite + remuneration
    total = round(min(max(total, 0), 100), 1)

    # ── Niveau ───────────────────────────────────────────────────
    if total < 30:
        niveau, alerte = "Critique",  True
    elif total < 50:
        niveau, alerte = "Faible",    True
    elif total < 65:
        niveau, alerte = "Moyen",     False
    elif total < 80:
        niveau, alerte = "Bon",       False
    else:
        niveau, alerte = "Excellent", False

    # ── Recommandations ──────────────────────────────────────────
    recommandations = []

    if data["OverTime"] == "Yes":
        recommandations.append("Réduire les heures supplémentaires.")
    if data["JobSatisfaction"] <= 2:
        recommandations.append("Enrichir les missions et responsabilités.")
    if data["WorkLifeBalance"] <= 2:
        recommandations.append("Proposer des horaires flexibles ou télétravail.")
    if data["YearsSinceLastPromotion"] >= 4:
        recommandations.append("Envisager une promotion ou évolution de poste.")
    if data["EnvironmentSatisfaction"] <= 2:
        recommandations.append("Améliorer l'environnement et les conditions de travail.")
    if data["DistanceFromHome"] > 25:
        recommandations.append("Envisager le télétravail partiel (trajet > 25 km).")
    elif data["DistanceFromHome"] > 15:
        recommandations.append("Proposer de la flexibilité pour les longs trajets (> 15 km).")

    if not recommandations:
        recommandations.append("Maintenir les bonnes conditions actuelles.")

    return {
        "wellbeing_score": total,
        "wellbeing_level": niveau,
        "alert":           alerte,
        "dimensions": {
            "satisfaction":              round(satisfaction, 1),
            "equilibre_pro_perso":       round(balance,      1),
            "stabilite_professionnelle": round(stabilite,    1),
            "remuneration":              round(remuneration, 1),
        },
        "recommandations": recommandations,
    }
