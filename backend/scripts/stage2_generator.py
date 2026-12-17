"""
STAGE 2 — Synthetic Document Generator
Generates 1000+ realistic variations of each Moroccan document type as PDFs.
Uses Faker for fake names/dates/orgs + templates per document type.

Usage:
    python stage2_generator.py                    # generate all types, 1000 each
    python stage2_generator.py --type note_de_service --count 50
    python stage2_generator.py --count 1000       # 1000 per type
"""

import os
import random
import argparse
from pathlib import Path
from datetime import datetime, timedelta

from faker import Faker
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY

# ── Setup ─────────────────────────────────────────────────────────────────────
OUTPUT_DIR = Path("generated")
fake_fr = Faker("fr_FR")
fake_ar = Faker("ar_AA")
Faker.seed(0)

W, H = A4

# ── Moroccan-specific data pools ──────────────────────────────────────────────
MOROCCAN_CITIES = [
    "Berkane", "Oujda", "Rabat", "Casablanca", "Fès", "Meknès",
    "Marrakech", "Tanger", "Agadir", "Nador", "Tétouan", "Safi",
    "El Jadida", "Kénitra", "Settat", "Beni Mellal", "Errachidia"
]

MOROCCAN_ORGS = [
    "Université Mohammed Premier d'Oujda",
    "ENIAD – École Nationale de l'Intelligence Artificielle et du Digital, Berkane",
    "Faculté des Sciences – Université Mohammed V, Rabat",
    "FSJES – Faculté des Sciences Juridiques, Économiques et Sociales, Oujda",
    "Ministère de l'Enseignement Supérieur et de la Recherche Scientifique",
    "Ministère de l'Éducation Nationale du Maroc",
    "Haut-Commissariat au Plan (HCP)",
    "Agence Nationale de Réglementation des Télécommunications (ANRT)",
    "Université Cadi Ayyad – Marrakech",
    "USMBA – Université Sidi Mohammed Ben Abdellah, Fès",
    "École Mohammadia d'Ingénieurs (EMI) – Rabat",
    "Institut National de Statistique et d'Économie Appliquée (INSEA)",
]

MOROCCAN_DEPARTMENTS = [
    "Direction des Ressources Humaines",
    "Service de la Scolarité",
    "Département Informatique",
    "Département Mathématiques",
    "Département Génie Électrique",
    "Division Administrative et Financière",
    "Bureau des Affaires Estudiantines",
    "Cellule Qualité et Développement",
    "Service des Examens et Concours",
    "Laboratoire d'Intelligence Artificielle",
]

SUBJECTS = [
    "Algorithmique et Structures de Données",
    "Intelligence Artificielle",
    "Réseaux Informatiques",
    "Base de Données Avancées",
    "Machine Learning",
    "Analyse Mathématique",
    "Probabilités et Statistiques",
    "Systèmes d'Exploitation",
    "Développement Web",
    "Traitement du Signal",
    "Sécurité Informatique",
    "Deep Learning",
    "Traitement Automatique du Langage Naturel",
    "Vision par Ordinateur",
    "Génie Logiciel",
]

FILIERES = ["IA", "GINF", "IRSI", "ROC", "SMI", "SMA", "SMP", "Informatique"]
YEARS = ["1ère année", "2ème année", "3ème année", "4ème année", "5ème année"]
SEMESTERS = ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"]

def random_date(start_year=2020, end_year=2026):
    start = datetime(start_year, 1, 1)
    end   = datetime(end_year, 12, 31)
    delta = end - start
    return (start + timedelta(days=random.randint(0, delta.days))).strftime("%d/%m/%Y")

def random_name():
    first = random.choice([
        "Mohammed", "Ahmed", "Youssef", "Ibrahim", "Omar", "Ayoub", "Hamza",
        "Karim", "Rachid", "Nabil", "Soufiane", "Anas", "Zakaria", "Abdelilah",
        "Fatima", "Khadija", "Zineb", "Amina", "Nadia", "Sara", "Meryem",
        "Imane", "Hajar", "Layla", "Loubna", "Salma", "Houda", "Nisrine"
    ])
    last = random.choice([
        "Alaoui", "Benali", "Cherkaoui", "Doukkali", "El Fassi", "Filali",
        "Ghali", "Hajji", "Idrissi", "Jabri", "Kabbaj", "Lahlou", "Mansouri",
        "Naciri", "Oujda", "Qassimi", "Raissouni", "Sabiri", "Tahiri", "Wahbi",
        "Amzil", "Bassour", "Soussi", "Sebbani", "Zouak", "Benmoussa",
        "Chraibi", "Andaloussi", "Berrada", "Bensouda"
    ])
    return f"{first} {last}"

def random_ref():
    year = random.randint(2020, 2026)
    num  = random.randint(100, 999)
    return f"N°{num}/{year}"

# ── ReportLab styles ──────────────────────────────────────────────────────────
styles = getSampleStyleSheet()
C_BLUE  = colors.HexColor("#0C447C")
C_TEAL  = colors.HexColor("#085041")
C_AMBER = colors.HexColor("#633806")
C_GRAY  = colors.HexColor("#444441")
C_LIGHT = colors.HexColor("#F1EFE8")
WHITE   = colors.white

def make_style(name, **kwargs):
    return ParagraphStyle(name, **kwargs)

TITLE_S = make_style("title", fontSize=14, fontName="Helvetica-Bold",
                      textColor=C_BLUE, alignment=TA_CENTER, spaceAfter=6)
HEAD_S  = make_style("head",  fontSize=11, fontName="Helvetica-Bold",
                      textColor=C_GRAY, spaceAfter=4)
BODY_S  = make_style("body",  fontSize=10, fontName="Helvetica",
                      textColor=C_GRAY, leading=15, spaceAfter=4, alignment=TA_JUSTIFY)
SMALL_S = make_style("small", fontSize=8,  fontName="Helvetica",
                      textColor=colors.HexColor("#777775"), leading=11)
RIGHT_S = make_style("right", fontSize=9,  fontName="Helvetica",
                      alignment=TA_RIGHT, textColor=C_GRAY)
CENTER_S= make_style("center",fontSize=10, fontName="Helvetica",
                      alignment=TA_CENTER, textColor=C_GRAY)

def header_block(org, dept, city, ref, date):
    """Standard Moroccan admin doc header."""
    elems = []
    elems.append(Paragraph(org.upper(), TITLE_S))
    elems.append(Paragraph(dept, CENTER_S))
    elems.append(HRFlowable(width="100%", thickness=0.5, color=C_BLUE))
    elems.append(Spacer(1, 0.3*cm))
    elems.append(Paragraph(f"Réf. : {ref}", RIGHT_S))
    elems.append(Paragraph(f"{city}, le {date}", RIGHT_S))
    elems.append(Spacer(1, 0.3*cm))
    return elems

def footer_block(signatory, title):
    return [
        Spacer(1, 1.0*cm),
        HRFlowable(width="40%", thickness=0.3, color=C_GRAY),
        Paragraph(f"{title}", SMALL_S),
        Paragraph(f"{signatory}", make_style("sign", fontSize=9, fontName="Helvetica-Bold",
                                              textColor=C_GRAY)),
    ]

# ═══════════════════════════════════════════════════════════════════════════════
# GENERATORS — one function per document type
# ═══════════════════════════════════════════════════════════════════════════════

def gen_note_de_service(dest: Path):
    org    = random.choice(MOROCCAN_ORGS)
    dept   = random.choice(MOROCCAN_DEPARTMENTS)
    city   = random.choice(MOROCCAN_CITIES)
    ref    = random_ref()
    date   = random_date()
    sender = random_name()
    title  = random.choice(["Le Directeur", "Le Doyen", "Le Chef de Département", "Le Responsable"])
    subject_choices = [
        "Organisation des examens de fin de semestre",
        "Rappel des règles de présence obligatoire",
        "Réunion pédagogique — merci de confirmer votre présence",
        "Mise à jour des emplois du temps — semaine prochaine",
        "Dépôt des notes dans le système de gestion",
        "Consignes relatives aux travaux pratiques",
        "Planification des soutenances de PFA",
        "Rappel : délai de soumission des rapports d'activité",
    ]
    subject = random.choice(subject_choices)
    body_sentences = [
        f"Suite aux décisions prises lors de la dernière réunion du conseil pédagogique tenue le {random_date()},",
        f"il est porté à la connaissance de l'ensemble du personnel et des étudiants de {dept}",
        f"que {subject.lower()}.",
        "",
        f"Tout le personnel est prié de prendre connaissance des dispositions ci-après et de s'y conformer strictement.",
        "",
        random.choice([
            f"Les intéressés voudront bien prendre les mesures nécessaires.",
            f"Pour tout renseignement complémentaire, veuillez contacter le bureau administratif.",
            f"La présente note de service prend effet à compter de la date de sa signature.",
        ]),
    ]

    doc = SimpleDocTemplate(str(dest), pagesize=A4,
                            leftMargin=2.5*cm, rightMargin=2.5*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    story = header_block(org, dept, city, ref, date)
    story.append(Paragraph("NOTE DE SERVICE", make_style("ns_title", fontSize=13,
                            fontName="Helvetica-Bold", textColor=C_BLUE, alignment=TA_CENTER)))
    story.append(Paragraph(f"Objet : {subject}", make_style("obj", fontSize=10,
                            fontName="Helvetica-Bold", textColor=C_GRAY, spaceBefore=12, spaceAfter=8)))
    for s in body_sentences:
        story.append(Paragraph(s, BODY_S) if s else Spacer(1, 0.3*cm))
    story += footer_block(sender, title)
    doc.build(story)


def gen_rapport(dest: Path):
    org   = random.choice(MOROCCAN_ORGS)
    dept  = random.choice(MOROCCAN_DEPARTMENTS)
    city  = random.choice(MOROCCAN_CITIES)
    ref   = random_ref()
    date  = random_date()
    author= random_name()
    period= random.choice(["Annuel 2024", "Semestriel S1 2024-2025", "Mensuel — Mars 2025",
                           "Trimestriel T2 2025", "de Stage", "de Fin d'Études"])
    topic = random.choice(["Activités pédagogiques", "Résultats des examens",
                           "Gestion administrative", "Recherche scientifique",
                           "Projets étudiants", "Coopération internationale"])

    doc = SimpleDocTemplate(str(dest), pagesize=A4,
                            leftMargin=2.5*cm, rightMargin=2.5*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    story = header_block(org, dept, city, ref, date)
    story.append(Paragraph(f"RAPPORT {period.upper()}", make_style("r_title", fontSize=13,
                            fontName="Helvetica-Bold", textColor=C_TEAL, alignment=TA_CENTER)))
    story.append(Paragraph(f"Domaine : {topic}", CENTER_S))
    story.append(Spacer(1, 0.5*cm))

    sections = [
        ("I. Introduction",
         f"Le présent rapport a pour objectif de présenter un bilan {period.lower()} des activités "
         f"menées au sein de {dept} de {org}. Il couvre la période allant du {random_date()} au {date}."),
        ("II. Activités réalisées",
         f"Durant cette période, {random.randint(3,15)} actions majeures ont été menées, incluant "
         f"des sessions de formation, des réunions de coordination et des travaux de terrain. "
         f"Un total de {random.randint(50,500)} personnes ont bénéficié de ces activités."),
        ("III. Résultats et indicateurs",
         f"Les indicateurs clés montrent une progression notable dans {topic.lower()}. "
         f"Le taux de réalisation des objectifs fixés atteint {random.randint(70,98)}%, "
         f"dépassant ainsi les prévisions initiales de {random.randint(5,20)}%."),
        ("IV. Difficultés rencontrées",
         f"Certaines contraintes ont été identifiées, notamment en matière de ressources humaines "
         f"et de délais administratifs. Des mesures correctives ont été engagées pour y remédier."),
        ("V. Recommandations et perspectives",
         f"Il est recommandé de renforcer les mécanismes de suivi et d'évaluation, "
         f"et d'allouer des ressources supplémentaires pour la période {random_date(2026,2027)}."),
    ]
    for sec_title, sec_body in sections:
        story.append(Paragraph(sec_title, HEAD_S))
        story.append(Paragraph(sec_body, BODY_S))
        story.append(Spacer(1, 0.3*cm))

    story += footer_block(author, "Auteur du rapport")
    doc.build(story)


def gen_compte_rendu(dest: Path):
    org   = random.choice(MOROCCAN_ORGS)
    dept  = random.choice(MOROCCAN_DEPARTMENTS)
    city  = random.choice(MOROCCAN_CITIES)
    date  = random_date()
    ref   = random_ref()
    n_attendees = random.randint(4, 14)
    attendees = [random_name() for _ in range(n_attendees)]
    chair = random_name()
    meeting_type = random.choice([
        "Conseil pédagogique", "Réunion de coordination", "Comité de direction",
        "Réunion de département", "Conseil scientifique", "Réunion de travail"
    ])

    doc = SimpleDocTemplate(str(dest), pagesize=A4,
                            leftMargin=2.5*cm, rightMargin=2.5*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    story = header_block(org, dept, city, ref, date)
    story.append(Paragraph(f"COMPTE RENDU DE {meeting_type.upper()}", make_style("cr_title",
                            fontSize=13, fontName="Helvetica-Bold",
                            textColor=C_AMBER, alignment=TA_CENTER)))
    story.append(Spacer(1, 0.4*cm))

    # Metadata table
    meta_rows = [
        ["Date :", date],
        ["Lieu :", f"Salle de réunion, {org.split('–')[0].strip()}"],
        ["Président(e) :", chair],
        ["Participants :", f"{n_attendees} membres présents"],
    ]
    mt = Table(meta_rows, colWidths=[4*cm, 12*cm])
    mt.setStyle(TableStyle([
        ("FONTNAME",  (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTSIZE",  (0,0), (-1,-1), 9),
        ("TEXTCOLOR", (0,0), (-1,-1), C_GRAY),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
    ]))
    story.append(mt)
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Liste des présents :", HEAD_S))
    story.append(Paragraph(" — ".join(attendees), SMALL_S))
    story.append(Spacer(1, 0.4*cm))

    story.append(Paragraph("Points discutés :", HEAD_S))
    points = [
        f"1. Présentation de l'ordre du jour par {chair}.",
        f"2. Examen du bilan des activités précédentes : {random.randint(80,100)}% des actions réalisées.",
        f"3. Discussion sur {random.choice(['les résultats des examens', 'le programme pédagogique', 'les projets en cours', 'le budget alloué'])}.",
        "4. Décisions prises : " + random.choice(["Approbation du calendrier", "Validation des listes", "Report de la date de soutenance", "Adoption du plan d'action"]) + ".",
        f"5. Prochaine réunion prévue le {random_date()}.",
    ]
    for p in points:
        story.append(Paragraph(p, BODY_S))

    story += footer_block(chair, "Président(e) de séance")
    doc.build(story)


def gen_examen(dest: Path):
    org      = random.choice(MOROCCAN_ORGS)
    dept     = random.choice(MOROCCAN_DEPARTMENTS)
    subject  = random.choice(SUBJECTS)
    filiere  = random.choice(FILIERES)
    year     = random.choice(YEARS)
    semester = random.choice(SEMESTERS)
    date     = random_date()
    duration = random.choice(["1h30", "2h00", "2h30", "3h00"])
    prof     = random_name()
    total_pts= random.choice([20, 40])

    doc = SimpleDocTemplate(str(dest), pagesize=A4,
                            leftMargin=2.5*cm, rightMargin=2.5*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    story = []
    story.append(Paragraph(org, CENTER_S))
    story.append(Paragraph(dept, CENTER_S))
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_BLUE))
    story.append(Spacer(1, 0.3*cm))

    info_rows = [
        [f"Module : {subject}", f"Filière : {filiere} — {year}"],
        [f"Semestre : {semester}", f"Date : {date}"],
        [f"Durée : {duration}", f"Responsable : {prof}"],
        [f"Documents autorisés : {'Aucun' if random.random() < 0.5 else 'Cours uniquement'}", f"Total : {total_pts} points"],
    ]
    it = Table(info_rows, colWidths=[9*cm, 8*cm])
    it.setStyle(TableStyle([
        ("FONTSIZE", (0,0), (-1,-1), 9),
        ("TEXTCOLOR",(0,0), (-1,-1), C_GRAY),
        ("GRID", (0,0), (-1,-1), 0.2, colors.lightgrey),
        ("BACKGROUND", (0,0), (-1,-1), C_LIGHT),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("LEFTPADDING", (0,0), (-1,-1), 6),
    ]))
    story.append(Paragraph(f"EXAMEN — {subject.upper()}", TITLE_S))
    story.append(it)
    story.append(Spacer(1, 0.5*cm))

    n_parts = random.randint(2, 4)
    pts_per_part = total_pts // n_parts
    question_verbs = ["Définir", "Expliquer", "Calculer", "Démontrer", "Comparer",
                      "Analyser", "Implémenter", "Décrire", "Justifier", "Détailler"]
    for p in range(1, n_parts + 1):
        story.append(Paragraph(f"Partie {p} — ({pts_per_part} points)", HEAD_S))
        n_questions = random.randint(2, 5)
        for q in range(1, n_questions + 1):
            verb = random.choice(question_verbs)
            pts  = round(pts_per_part / n_questions, 1)
            story.append(Paragraph(
                f"Q{q}. ({pts} pts) {verb} le concept de "
                f"{random.choice(['complexité algorithmique', 'réseau de neurones', 'normalisation de base de données', 'protocole TCP/IP', 'régression logistique', 'arbre de décision', 'hachage cryptographique', 'transformée de Fourier'])} "
                f"en donnant un exemple concret.",
                BODY_S))
        story.append(Spacer(1, 0.2*cm))

    story.append(HRFlowable(width="100%", thickness=0.3, color=C_GRAY))
    story.append(Paragraph("Bonne chance à tous les étudiants !", make_style("gc",
                            fontSize=9, fontName="Helvetica-Oblique",
                            textColor=C_GRAY, alignment=TA_CENTER)))
    doc.build(story)


def gen_releve_notes(dest: Path):
    org      = random.choice(MOROCCAN_ORGS)
    student  = random_name()
    cne      = f"R{random.randint(100000000, 999999999)}"
    filiere  = random.choice(FILIERES)
    year     = random.choice(YEARS)
    semester = random.choice(SEMESTERS)
    year_ac  = random.choice(["2022-2023", "2023-2024", "2024-2025", "2025-2026"])
    date     = random_date()

    n_modules = random.randint(5, 8)
    modules   = random.sample(SUBJECTS, min(n_modules, len(SUBJECTS)))
    rows = [["Module", "Coeff.", "Note /20", "Résultat"]]
    total_coeff = 0
    total_points = 0
    for m in modules:
        coeff = random.choice([1, 1.5, 2, 2, 3])
        note  = round(random.uniform(6, 19), 2)
        result = "Validé" if note >= 10 else "Ajourné"
        rows.append([m, str(coeff), f"{note:.2f}", result])
        total_coeff += coeff
        total_points += note * coeff
    moy = round(total_points / total_coeff, 2)
    rows.append(["MOYENNE GÉNÉRALE", "", f"{moy:.2f}", "Admis" if moy >= 10 else "Ajourné"])

    doc = SimpleDocTemplate(str(dest), pagesize=A4,
                            leftMargin=2.5*cm, rightMargin=2.5*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    story = []
    story.append(Paragraph(org.upper(), TITLE_S))
    story.append(Paragraph("RELEVÉ DE NOTES", make_style("rn", fontSize=14,
                            fontName="Helvetica-Bold", textColor=C_TEAL, alignment=TA_CENTER)))
    story.append(Spacer(1, 0.4*cm))
    info = [
        [f"Étudiant(e) : {student}", f"CNE : {cne}"],
        [f"Filière : {filiere} — {year}", f"Année universitaire : {year_ac}"],
        [f"Semestre : {semester}", f"Date d'édition : {date}"],
    ]
    it = Table(info, colWidths=[9.5*cm, 8*cm])
    it.setStyle(TableStyle([
        ("FONTSIZE", (0,0),(-1,-1), 9), ("TEXTCOLOR",(0,0),(-1,-1), C_GRAY),
        ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4),
        ("LEFTPADDING",(0,0),(-1,-1),6),
        ("BACKGROUND",(0,0),(-1,-1), C_LIGHT),
        ("GRID",(0,0),(-1,-1),0.2,colors.lightgrey),
    ]))
    story.append(it)
    story.append(Spacer(1, 0.5*cm))

    nt = Table(rows, colWidths=[9*cm, 2.5*cm, 3*cm, 3*cm])
    nt.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0),  C_TEAL),
        ("TEXTCOLOR",     (0,0), (-1,0),  WHITE),
        ("FONTNAME",      (0,0), (-1,0),  "Helvetica-Bold"),
        ("ROWBACKGROUNDS",(0,1), (-1,-2), [WHITE, C_LIGHT]),
        ("BACKGROUND",    (0,-1),(-1,-1), colors.HexColor("#FAEEDA")),
        ("FONTNAME",      (0,-1),(-1,-1), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 9),
        ("GRID",          (0,0), (-1,-1), 0.3, colors.lightgrey),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
    ]))
    story.append(nt)
    story.append(Spacer(1, 0.8*cm))
    story.append(Paragraph(f"Le Chef du Service de la Scolarité", BODY_S))
    story.append(Paragraph(random_name(), make_style("scol", fontSize=10,
                            fontName="Helvetica-Bold", textColor=C_GRAY)))
    doc.build(story)


def gen_attestation(dest: Path):
    org   = random.choice(MOROCCAN_ORGS)
    city  = random.choice(MOROCCAN_CITIES)
    date  = random_date()
    student = random_name()
    cne     = f"R{random.randint(100000000, 999999999)}"
    filiere = random.choice(FILIERES)
    year    = random.choice(YEARS)
    year_ac = random.choice(["2022-2023", "2023-2024", "2024-2025", "2025-2026"])
    type_att = random.choice([
        "d'inscription", "de scolarité", "de réussite",
        "de présence aux examens", "de diplôme"
    ])
    signatory = random_name()
    sig_title = random.choice(["Le Doyen", "Le Directeur", "La Directrice", "Le Président"])

    doc = SimpleDocTemplate(str(dest), pagesize=A4,
                            leftMargin=3*cm, rightMargin=3*cm,
                            topMargin=2.5*cm, bottomMargin=2.5*cm)
    story = []
    story.append(Paragraph(org.upper(), TITLE_S))
    story.append(HRFlowable(width="100%", thickness=1, color=C_BLUE))
    story.append(Spacer(1, 1.0*cm))
    story.append(Paragraph(f"ATTESTATION {type_att.upper()}", make_style("att_title",
                            fontSize=16, fontName="Helvetica-Bold",
                            textColor=C_BLUE, alignment=TA_CENTER, spaceAfter=12)))
    story.append(Spacer(1, 0.5*cm))

    body = (
        f"Le soussigné, {sig_title} de {org}, atteste que l'étudiant(e) "
        f"<b>{student}</b>, porteur(se) du CNE <b>{cne}</b>, "
        f"est régulièrement inscrit(e) en <b>{year}</b> de la filière "
        f"<b>{filiere}</b> pour l'année universitaire <b>{year_ac}</b>."
    )
    story.append(Paragraph(body, make_style("att_body", fontSize=11, fontName="Helvetica",
                            textColor=C_GRAY, leading=20, alignment=TA_JUSTIFY,
                            spaceAfter=16)))
    story.append(Paragraph(
        "Cette attestation est délivrée à l'intéressé(e) pour servir et valoir ce que de droit.",
        make_style("srv", fontSize=10, fontName="Helvetica-Oblique",
                   textColor=C_GRAY, alignment=TA_CENTER, spaceAfter=30)))
    story.append(Spacer(1, 1.5*cm))
    story.append(Paragraph(f"Fait à {city}, le {date}", RIGHT_S))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(sig_title, make_style("sigt", fontSize=10,
                            fontName="Helvetica-Bold", textColor=C_GRAY, alignment=TA_RIGHT)))
    story.append(Paragraph(signatory, RIGHT_S))
    doc.build(story)


def gen_cours(dest: Path):
    org     = random.choice(MOROCCAN_ORGS)
    prof    = random_name()
    subject = random.choice(SUBJECTS)
    filiere = random.choice(FILIERES)
    year    = random.choice(YEARS)
    chapter = random.randint(1, 8)
    chapter_title = random.choice([
        "Introduction et concepts fondamentaux",
        "Structures de données et algorithmes",
        "Modèles mathématiques et formalismes",
        "Architectures et systèmes",
        "Méthodes d'optimisation",
        "Applications pratiques",
        "Évaluation et métriques de performance",
        "Perspectives et recherches actuelles",
    ])

    doc = SimpleDocTemplate(str(dest), pagesize=A4,
                            leftMargin=2.5*cm, rightMargin=2.5*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    story = []
    story.append(Paragraph(org, CENTER_S))
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_TEAL))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(f"Module : {subject}", TITLE_S))
    story.append(Paragraph(f"Filière {filiere} — {year}  |  Prof. {prof}", CENTER_S))
    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph(f"Chapitre {chapter} : {chapter_title}", make_style("chap",
                            fontSize=12, fontName="Helvetica-Bold",
                            textColor=C_TEAL, spaceAfter=10)))

    paragraphs = [
        f"Ce chapitre aborde les fondements théoriques de {subject.lower()}, en s'appuyant sur "
        f"les travaux récents dans le domaine. Nous introduisons les notions clés qui seront "
        f"utilisées tout au long du cours.",

        f"La première notion importante est celle de la complexité algorithmique, qui mesure "
        f"l'efficacité d'un algorithme en termes de temps et d'espace mémoire requis. On distingue "
        f"généralement la complexité dans le meilleur cas, le cas moyen et le pire cas.",

        f"Pour illustrer ces concepts, considérons l'exemple suivant : soit un ensemble de "
        f"{random.randint(100, 10000)} éléments à trier. L'algorithme de tri rapide (Quicksort) "
        f"présente une complexité moyenne de O(n log n), ce qui le rend très efficace en pratique.",

        f"Dans le cadre de {filiere}, ces notions trouvent des applications directes dans "
        f"l'optimisation des systèmes embarqués, le traitement du signal et la conception "
        f"d'architectures logicielles performantes.",

        f"En conclusion de ce chapitre, nous retenons que la maîtrise de {subject.lower()} "
        f"constitue un prérequis essentiel pour tout ingénieur souhaitant développer des "
        f"solutions intelligentes et efficaces.",
    ]
    for para in paragraphs:
        story.append(Paragraph(para, BODY_S))
        story.append(Spacer(1, 0.2*cm))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Exercices d'application :", HEAD_S))
    for ex in range(1, random.randint(2, 5) + 1):
        story.append(Paragraph(
            f"Exercice {ex} : {random.choice(['Implémenter', 'Analyser', 'Comparer', 'Concevoir'])} "
            f"un algorithme permettant de {random.choice(['trier une liste', 'rechercher un élément', 'construire un graphe', 'optimiser une fonction'])} "
            f"avec une complexité de O(n log n) au maximum.",
            BODY_S))

    doc.build(story)


# ═══════════════════════════════════════════════════════════════════════════════
# DISPATCH TABLE
# ═══════════════════════════════════════════════════════════════════════════════
GENERATORS = {
    "note_de_service":  gen_note_de_service,
    "rapport":          gen_rapport,
    "compte_rendu":     gen_compte_rendu,
    "examen":           gen_examen,
    "releve_notes":     gen_releve_notes,
    "attestation":      gen_attestation,
    "cours":            gen_cours,
}

def generate_all(doc_type: str, count: int):
    type_dir = OUTPUT_DIR / doc_type
    type_dir.mkdir(parents=True, exist_ok=True)
    print(f"\nGenerating {count} × '{doc_type}' ...", flush=True)
    gen_fn = GENERATORS[doc_type]
    success = 0
    for i in range(count):
        dest = type_dir / f"{doc_type}_{i+1:05d}.pdf"
        try:
            gen_fn(dest)
            success += 1
            if (i + 1) % 100 == 0:
                print(f"  {i+1}/{count} done", flush=True)
        except Exception as e:
            print(f"  [!] Error on {i}: {e}")
    print(f"  ✓ {success}/{count} generated in {type_dir}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--type",  choices=list(GENERATORS.keys()), default=None)
    parser.add_argument("--count", type=int, default=1000)
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    types_to_run = [args.type] if args.type else list(GENERATORS.keys())
    for dt in types_to_run:
        generate_all(dt, args.count)

    total = len(types_to_run) * args.count
    print(f"\n{'='*50}")
    print(f"DONE — {total} PDFs generated across {len(types_to_run)} document types")
    print(f"Output: {OUTPUT_DIR.resolve()}")

if __name__ == "__main__":
    main()
