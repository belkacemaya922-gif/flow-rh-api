from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import cm
from datetime import datetime, timezone
import io


def generate_pdf_report(prediction: dict, employee: dict, username: str) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # ─── TITRE ───
    title_style = ParagraphStyle(
        "Title", parent=styles["Title"],
        fontSize=20, textColor=colors.HexColor("#1F4E79"),
        spaceAfter=10,
    )
    elements.append(Paragraph("Rapport de Prédiction RH", title_style))
    elements.append(Paragraph("Attrition & Bien-être des Employés", styles["Normal"]))
    elements.append(Spacer(1, 0.5*cm))

    # ─── INFOS GÉNÉRALES ───
    elements.append(Paragraph("Informations Générales", styles["Heading2"]))
    # BUG FIX : datetime.now() naïf → timezone.utc pour cohérence
    now_str = datetime.now(timezone.utc).strftime("%d/%m/%Y à %H:%M (UTC)")
    info_data = [
        ["Généré par",      username],
        ["Date",            now_str],
        ["Département",     employee.get("Department", "-")],
        ["Poste",           employee.get("JobRole", "-")],
        ["Âge",             str(employee.get("Age", "-"))],
        ["Salaire mensuel", f"{employee.get('MonthlyIncome', '-')} $"],
    ]
    info_table = Table(info_data, colWidths=[5*cm, 11*cm])
    info_table.setStyle(TableStyle([
        # ROWBACKGROUNDS avant BACKGROUND pour ne pas être écrasé
        ("ROWBACKGROUNDS", (1, 0), (-1, -1), [colors.HexColor("#EBF3FB"), colors.white]),
        ("BACKGROUND",     (0, 0), (0, -1), colors.HexColor("#2E75B6")),
        ("TEXTCOLOR",      (0, 0), (0, -1), colors.white),
        ("FONTNAME",  (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",  (0, 0), (-1, -1), 10),
        ("GRID",      (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("PADDING",   (0, 0), (-1, -1), 8),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 0.5*cm))

    # ─── RÉSULTAT ATTRITION ───
    elements.append(Paragraph("Résultat de la Prédiction", styles["Heading2"]))

    risk = prediction.get("attrition_risk", "Faible")
    prob = prediction.get("attrition_probability", 0)

    if risk == "Élevé":
        risk_color = colors.HexColor("#C0392B")
        risk_bg    = colors.HexColor("#FADBD8")
    elif risk == "Moyen":
        risk_color = colors.HexColor("#E67E22")
        risk_bg    = colors.HexColor("#FDEBD0")
    else:
        risk_color = colors.HexColor("#1E8449")
        risk_bg    = colors.HexColor("#D5F5E3")

    result_data = [
        ["Probabilité d'attrition", f"{round(prob * 100, 1)} %"],
        ["Niveau de risque",        risk],
        ["Prédiction",              "Va partir" if prediction.get("prediction") else "Reste"],
        ["Recommandation",          prediction.get("message", "-")],
    ]
    result_table = Table(result_data, colWidths=[6*cm, 10*cm])
    result_table.setStyle(TableStyle([
        # ROWBACKGROUNDS AVANT les BACKGROUND spécifiques (sinon écrasement)
        ("ROWBACKGROUNDS", (1, 0), (-1, -1), [colors.HexColor("#EBF3FB"), colors.white]),
        ("BACKGROUND",     (0, 0), (0, -1),  colors.HexColor("#1F4E79")),
        ("TEXTCOLOR",      (0, 0), (0, -1),  colors.white),
        ("BACKGROUND",     (1, 1), (1, 1),   risk_bg),
        ("TEXTCOLOR",      (1, 1), (1, 1),   risk_color),
        ("FONTNAME",  (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",  (0, 0), (-1, -1), 10),
        ("GRID",      (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("PADDING",   (0, 0), (-1, -1), 8),
    ]))
    elements.append(result_table)
    elements.append(Spacer(1, 0.5*cm))

    # ─── DONNÉES EMPLOYÉ ───
    elements.append(Paragraph("Données de l'Employé", styles["Heading2"]))
    emp_data = [["Variable", "Valeur"]]
    important = [
        "Age", "JobSatisfaction", "WorkLifeBalance",
        "OverTime", "YearsAtCompany", "MonthlyIncome",
        "Department", "JobRole", "MaritalStatus",
        "DistanceFromHome", "BusinessTravel",
    ]
    for key in important:
        if key in employee:
            emp_data.append([key, str(employee[key])])

    emp_table = Table(emp_data, colWidths=[7*cm, 9*cm])
    emp_table.setStyle(TableStyle([
        ("BACKGROUND",     (0, 0), (-1, 0),  colors.HexColor("#2E75B6")),
        ("TEXTCOLOR",      (0, 0), (-1, 0),  colors.white),
        ("FONTNAME",  (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",  (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#EBF3FB"), colors.white]),
        ("GRID",      (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("PADDING",   (0, 0), (-1, -1), 8),
    ]))
    elements.append(emp_table)
    elements.append(Spacer(1, 0.5*cm))

    # ─── PIED DE PAGE ───
    footer_style = ParagraphStyle(
        "Footer", parent=styles["Normal"],
        fontSize=8, textColor=colors.grey, alignment=1,
    )
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph(
        "Document généré automatiquement par FlowRH — Confidentiel RH",
        footer_style,
    ))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
