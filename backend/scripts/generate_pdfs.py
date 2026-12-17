"""
generate_pdfs.py — Génère des PDFs synthétiques pour les types manquants
Place ce fichier dans : backend/
Lance : python generate_pdfs.py

Crée les dossiers :
  backend/ocr/generated/rapport_etude/
  backend/ocr/generated/proces_verbal/
  backend/ocr/generated/decision_admin/
  backend/ocr/generated/correspondance/
  backend/ocr/generated/contrat/
  backend/ocr/generated/appel_offres/
  backend/ocr/generated/formulaire/
  backend/ocr/generated/td_tp/
  backend/ocr/generated/emploi_du_temps/
  backend/ocr/generated/rapport_pfa_pfe/
"""

import random
import os
from pathlib import Path
from datetime import datetime, timedelta
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable

OUTPUT_BASE = Path("ocr/generated")
DOCS_PER_TYPE = 300

# ── Données aléatoires Maroc ───────────────────────────────────
VILLES     = ["Casablanca","Rabat","Fès","Marrakech","Agadir","Oujda",
               "Meknès","Tanger","Berkane","Kénitra","Salé","Tétouan"]
PRENOMS    = ["Mohammed","Ahmed","Fatima","Aicha","Youssef","Karim",
               "Sara","Nadia","Omar","Hassan","Laila","Rachid","Zineb","Imane"]
NOMS       = ["Benali","Alami","Chakir","Idrissi","Mansouri","Berrada",
               "Tahiri","Naciri","Benomar","Filali","Chraibi","Ziani"]
MINISTERES = ["Ministère de l'Éducation Nationale",
               "Ministère de la Santé","Ministère de l'Intérieur",
               "Ministère des Finances","Ministère de la Justice",
               "Ministère de l'Enseignement Supérieur"]
ECOLES     = ["ENIAD Berkane","Université Cadi Ayyad","ENSA Oujda",
               "FST Fès","ENCG Agadir","EST Salé","ENSAM Meknès",
               "Université Mohammed V Rabat","ENSA Casablanca"]
MATIERES   = ["Algorithmique","Bases de données","Réseaux informatiques",
               "Programmation Python","Intelligence Artificielle",
               "Mathématiques discrètes","Statistiques","Analyse numérique",
               "Systèmes d'exploitation","Génie logiciel"]

def rnd_name():    return f"{random.choice(PRENOMS)} {random.choice(NOMS)}"
def rnd_city():    return random.choice(VILLES)
def rnd_ref():     return f"N°{random.randint(1,999):03d}/{datetime.now().year}"
def rnd_date(offset=0):
    d = datetime.now() - timedelta(days=random.randint(0,365)+offset)
    return d.strftime("%d/%m/%Y")
def rnd_ministry(): return random.choice(MINISTERES)
def rnd_school():   return random.choice(ECOLES)

# ── Style PDF ──────────────────────────────────────────────────
def make_doc(filepath):
    return SimpleDocTemplate(str(filepath), pagesize=A4,
        leftMargin=2.5*cm, rightMargin=2.5*cm,
        topMargin=2*cm, bottomMargin=2*cm)

def s(name, **kw):
    return ParagraphStyle(name, **kw)

S_TITLE  = s("title",  fontName="Helvetica-Bold",    fontSize=13, alignment=TA_CENTER, spaceAfter=6)
S_HEADER = s("header", fontName="Helvetica-Bold",    fontSize=10, alignment=TA_CENTER, spaceAfter=4)
S_BODY   = s("body",   fontName="Helvetica",         fontSize=10, leading=16, spaceAfter=6, alignment=TA_JUSTIFY)
S_BOLD   = s("bold",   fontName="Helvetica-Bold",    fontSize=10, leading=14, spaceAfter=4)
S_RIGHT  = s("right",  fontName="Helvetica",         fontSize=10, alignment=TA_RIGHT, spaceAfter=4)
S_CENTER = s("center", fontName="Helvetica",         fontSize=10, alignment=TA_CENTER, spaceAfter=4)
S_SMALL  = s("small",  fontName="Helvetica-Oblique", fontSize=9,  leading=13, spaceAfter=4)
S_ART    = s("art",    fontName="Helvetica-Bold",    fontSize=10, spaceAfter=3)

def sp(h=8): return Spacer(1, h)
def hr():    return HRFlowable(width="100%", thickness=0.5, color=colors.grey, spaceAfter=8, spaceBefore=4)

# ── Générateurs PDF ────────────────────────────────────────────

def gen_rapport_etude(filepath):
    doc = make_doc(filepath)
    story = []
    school = rnd_school()
    sujet  = random.choice([
        "l'impact des technologies numériques sur l'enseignement supérieur",
        "la digitalisation des services administratifs marocains",
        "l'analyse du marché de l'emploi dans le secteur IT au Maroc",
        "les systèmes d'information dans les établissements publics",
        "l'optimisation des processus documentaires par l'intelligence artificielle",
    ])
    story += [
        Paragraph(school, S_HEADER),
        Paragraph("Direction de la Recherche et des Études", S_CENTER),
        hr(),
        Paragraph(f"RAPPORT D'ÉTUDE {rnd_ref()}", S_TITLE),
        Paragraph(f"Date : {rnd_date()}", S_RIGHT),
        sp(),
        Paragraph(f"Objet : Étude portant sur {sujet}", S_BOLD),
        hr(),
        Paragraph("I. Introduction et contexte", S_BOLD),
        Paragraph(f"La présente étude a été réalisée dans le cadre des travaux de recherche menés par {school}. Elle vise à analyser {sujet} et à proposer des recommandations adaptées au contexte marocain.", S_BODY),
        sp(),
        Paragraph("II. Méthodologie adoptée", S_BOLD),
        Paragraph(f"Notre approche méthodologique repose sur une revue bibliographique approfondie, des entretiens semi-directifs avec {random.randint(10,50)} experts du domaine, et une analyse quantitative des données collectées sur le terrain.", S_BODY),
        sp(),
        Paragraph("III. Résultats et analyse", S_BOLD),
        Paragraph(f"Les résultats obtenus révèlent des tendances significatives. Sur les {random.randint(100,500)} structures enquêtées, {random.randint(60,90)}% ont exprimé un besoin urgent en matière de modernisation de leurs outils.", S_BODY),
        sp(),
        Paragraph("IV. Recommandations", S_BOLD),
        Paragraph("Au terme de cette étude, nous recommandons :", S_BODY),
        Paragraph("• Renforcer les capacités institutionnelles dans ce domaine", S_BODY),
        Paragraph("• Allouer les ressources nécessaires à la mise en œuvre", S_BODY),
        Paragraph("• Créer un comité de suivi et d'évaluation permanent", S_BODY),
        sp(),
        Paragraph("V. Conclusion", S_BOLD),
        Paragraph(f"Cette étude constitue un apport précieux pour les décideurs souhaitant mieux comprendre {sujet}.", S_BODY),
        sp(20),
        Paragraph(f"Rédigé par : {rnd_name()}", S_RIGHT),
        Paragraph(f"Date : {rnd_date()}", S_RIGHT),
    ]
    doc.build(story)

def gen_proces_verbal(filepath):
    doc = make_doc(filepath)
    story = []
    story += [
        Paragraph(rnd_ministry(), S_HEADER),
        Paragraph(rnd_school(), S_CENTER),
        hr(),
        Paragraph(f"PROCÈS-VERBAL DE RÉUNION {rnd_ref()}", S_TITLE),
        Paragraph(f"Date de la réunion : {rnd_date()}", S_CENTER),
        hr(),
        Paragraph("Présents :", S_BOLD),
        Paragraph(f"• {rnd_name()} — Président de séance", S_BODY),
        Paragraph(f"• {rnd_name()} — Secrétaire de séance", S_BODY),
        Paragraph(f"• {rnd_name()} — Membre", S_BODY),
        Paragraph(f"• {rnd_name()} — Membre", S_BODY),
        Paragraph(f"• {rnd_name()} — Membre invité", S_BODY),
        sp(),
        Paragraph("Ordre du jour :", S_BOLD),
        Paragraph("1. Approbation du procès-verbal de la réunion précédente", S_BODY),
        Paragraph("2. Point sur l'avancement des projets en cours", S_BODY),
        Paragraph("3. Examen des dossiers soumis", S_BODY),
        Paragraph("4. Questions diverses", S_BODY),
        hr(),
        Paragraph("Déroulement de la séance :", S_BOLD),
        Paragraph(f"Point 1 — Le procès-verbal de la séance précédente est approuvé à l'unanimité après lecture et adoption des corrections proposées.", S_BODY),
        sp(4),
        Paragraph(f"Point 2 — Le responsable des projets présente un bilan d'avancement. {random.randint(70,95)}% des objectifs fixés ont été atteints. Des délais supplémentaires sont accordés pour les points restants.", S_BODY),
        sp(4),
        Paragraph(f"Point 3 — Les dossiers soumis sont examinés. Après délibération, l'assemblée décide d'approuver {random.randint(3,7)} dossiers et d'en renvoyer {random.randint(1,3)} pour complément.", S_BODY),
        sp(4),
        Paragraph("Point 4 — Aucune question diverse n'est soulevée.", S_BODY),
        hr(),
        Paragraph(f"La séance est levée à {random.randint(11,17)}h{random.choice(['00','15','30','45'])}.", S_BODY),
        sp(20),
    ]
    t = Table([
        [Paragraph("Le Secrétaire", S_CENTER), Paragraph("Le Président", S_CENTER)],
        [Paragraph(rnd_name(), S_CENTER),       Paragraph(rnd_name(), S_CENTER)],
        [Paragraph("___________________", S_CENTER), Paragraph("___________________", S_CENTER)],
    ], colWidths=["50%","50%"])
    t.setStyle(TableStyle([("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)]))
    story.append(t)
    doc.build(story)

def gen_decision_admin(filepath):
    doc = make_doc(filepath)
    story = []
    story += [
        Paragraph(rnd_ministry(), S_HEADER),
        hr(),
        Paragraph(f"DÉCISION {rnd_ref()}", S_TITLE),
        hr(),
        Paragraph("Vu la loi relative à l'organisation administrative du Royaume,", S_BODY),
        Paragraph(f"Vu le décret n°{random.randint(1,9)}-{random.randint(100,999)} du {rnd_date()},", S_BODY),
        Paragraph(f"Vu la demande formulée par {rnd_name()} en date du {rnd_date()},", S_BODY),
        Paragraph("Vu l'avis favorable de la commission compétente,", S_BODY),
        sp(),
        Paragraph("DÉCIDE :", S_TITLE),
        sp(),
        Paragraph("Article Premier :", S_ART),
        Paragraph(f"Est {random.choice(['nommé','affecté','autorisé','désigné'])} à compter du {rnd_date()}, Monsieur/Madame {rnd_name()}, au poste de {random.choice(['Chef de Service','Responsable de Division','Coordinateur','Chargé de mission'])}.", S_BODY),
        sp(4),
        Paragraph("Article 2 :", S_ART),
        Paragraph("La présente décision prend effet à compter de la date de signature. Elle sera enregistrée et communiquée partout où besoin sera.", S_BODY),
        sp(4),
        Paragraph("Article 3 :", S_ART),
        Paragraph("Toutes dispositions antérieures contraires à la présente décision sont abrogées.", S_BODY),
        sp(20),
        Paragraph(f"Fait à {rnd_city()}, le {rnd_date()}", S_RIGHT),
        sp(8),
        Paragraph("Le Ministre / Directeur Général", S_RIGHT),
        Paragraph(rnd_name(), S_RIGHT),
        Paragraph("Cachet et signature : ___________________", S_RIGHT),
    ]
    doc.build(story)

def gen_correspondance(filepath):
    doc = make_doc(filepath)
    expediteur   = rnd_name()
    destinataire = rnd_name()
    story = []
    story += [
        Paragraph(rnd_ministry(), S_HEADER),
        Paragraph(f"{rnd_city()}, le {rnd_date()}", S_RIGHT),
        sp(),
        Paragraph(f"De : {expediteur}", S_BODY),
        Paragraph(f"     {random.choice(['Directeur','Chef de Service','Responsable','Coordinateur'])}", S_BODY),
        sp(4),
        Paragraph(f"À : {destinataire}", S_BODY),
        Paragraph(f"    {random.choice(['Directeur Régional','Chef de Division','Responsable'])}", S_BODY),
        sp(4),
        Paragraph(f"Objet : {random.choice(['Transmission de documents','Demande d information','Suite à votre courrier','Invitation à une réunion','Compte rendu de visite'])}", S_BOLD),
        Paragraph(f"Référence : {rnd_ref()}", S_BODY),
        hr(),
        Paragraph("Monsieur/Madame,", S_BODY),
        sp(4),
        Paragraph(f"J'ai l'honneur de vous faire parvenir, ci-joint, les documents relatifs au dossier sus-mentionné en date du {rnd_date()}.", S_BODY),
        sp(4),
        Paragraph(f"Je vous serais reconnaissant(e) de bien vouloir {random.choice(['accuser réception du présent courrier','prendre les dispositions nécessaires','me faire parvenir votre avis dans les meilleurs délais','examiner ce dossier en priorité'])}.", S_BODY),
        sp(4),
        Paragraph("Dans l'attente de votre retour, je reste à votre disposition pour tout renseignement complémentaire.", S_BODY),
        sp(4),
        Paragraph("Veuillez agréer, Monsieur/Madame, l'expression de mes salutations distinguées.", S_BODY),
        sp(20),
        Paragraph(expediteur, S_RIGHT),
        Paragraph("Signature : ___________________", S_RIGHT),
        Paragraph("Cachet : ___________________", S_RIGHT),
    ]
    doc.build(story)

def gen_contrat(filepath):
    doc = make_doc(filepath)
    story = []
    story += [
        Paragraph(f"CONTRAT {rnd_ref()}", S_TITLE),
        hr(),
        Paragraph("Entre les soussignés :", S_BOLD),
        sp(4),
        Paragraph("D'une part :", S_BOLD),
        Paragraph(f"Nom/Raison sociale : {rnd_name()}", S_BODY),
        Paragraph(f"CIN/Registre : {random.randint(10000000,99999999)}", S_BODY),
        Paragraph(f"Adresse : {random.randint(1,200)}, Rue {rnd_name()}, {rnd_city()}", S_BODY),
        Paragraph("Ci-après dénommé « LE PRESTATAIRE »", S_SMALL),
        sp(4),
        Paragraph("D'autre part :", S_BOLD),
        Paragraph(f"Nom/Raison sociale : {rnd_name()}", S_BODY),
        Paragraph(f"CIN/Registre : {random.randint(10000000,99999999)}", S_BODY),
        Paragraph(f"Adresse : {random.randint(1,200)}, Rue {rnd_name()}, {rnd_city()}", S_BODY),
        Paragraph("Ci-après dénommé « LE BÉNÉFICIAIRE »", S_SMALL),
        hr(),
        Paragraph("ARTICLE 1 — OBJET DU CONTRAT", S_ART),
        Paragraph(f"Le présent contrat a pour objet {random.choice(['la prestation de services informatiques','la fourniture de matériel bureautique','la réalisation de travaux de maintenance','la mise à disposition de ressources humaines'])}.", S_BODY),
        sp(4),
        Paragraph("ARTICLE 2 — DURÉE", S_ART),
        Paragraph(f"Le présent contrat est conclu pour une durée de {random.randint(6,24)} mois, à compter du {rnd_date()} jusqu'au {rnd_date(365)}.", S_BODY),
        sp(4),
        Paragraph("ARTICLE 3 — MONTANT ET PAIEMENT", S_ART),
        Paragraph(f"Le montant global est fixé à {random.randint(5000,500000):,} MAD TTC. Le règlement s'effectuera par {random.choice(['virement bancaire','chèque','espèces'])}.", S_BODY),
        sp(4),
        Paragraph("ARTICLE 4 — RÉSILIATION", S_ART),
        Paragraph(f"Le présent contrat peut être résilié moyennant un préavis de {random.randint(1,3)} mois.", S_BODY),
        sp(20),
    ]
    t = Table([
        [Paragraph("LE PRESTATAIRE", S_CENTER), Paragraph("LE BÉNÉFICIAIRE", S_CENTER)],
        [Paragraph(rnd_name(), S_CENTER),        Paragraph(rnd_name(), S_CENTER)],
        [Paragraph("Signature : ___________", S_CENTER), Paragraph("Signature : ___________", S_CENTER)],
    ], colWidths=["50%","50%"])
    story.append(t)
    doc.build(story)

def gen_appel_offres(filepath):
    doc = make_doc(filepath)
    story = []
    story += [
        Paragraph(rnd_ministry(), S_HEADER),
        hr(),
        Paragraph(f"APPEL D'OFFRES OUVERT {rnd_ref()}", S_TITLE),
        Paragraph(f"Objet : {random.choice(['Acquisition de matériel informatique','Travaux d aménagement et de rénovation','Services de nettoyage et d entretien','Fourniture de consommables de bureau','Prestation de services de gardiennage'])}", S_CENTER),
        Paragraph(f"Montant estimé : {random.randint(50000,5000000):,} MAD TTC", S_CENTER),
        hr(),
        Paragraph("AVIS D'APPEL D'OFFRES", S_BOLD),
        Paragraph(f"La {rnd_school()} lance un appel d'offres ouvert pour la réalisation des prestations citées ci-dessus.", S_BODY),
        sp(),
        Paragraph("Conditions de participation :", S_BOLD),
        Paragraph("Les soumissionnaires doivent fournir :", S_BODY),
        Paragraph("1. Une copie légalisée du registre de commerce", S_BODY),
        Paragraph("2. L'attestation fiscale en cours de validité", S_BODY),
        Paragraph("3. L'attestation CNSS en cours de validité", S_BODY),
        Paragraph(f"4. Le cautionnement provisoire de {random.randint(1,3)}% du montant estimé", S_BODY),
        Paragraph("5. Le dossier technique avec références similaires", S_BODY),
        sp(),
        Paragraph("Retrait du cahier des charges :", S_BOLD),
        Paragraph(f"Le cahier des charges peut être retiré contre paiement de {random.randint(100,500)} MAD non remboursables.", S_BODY),
        sp(),
        Paragraph("Dépôt des offres :", S_BOLD),
        Paragraph(f"Les offres doivent être déposées avant le {rnd_date(-30)} à {random.randint(8,16)}h00.", S_BODY),
        sp(),
        Paragraph("Séance d'ouverture des plis :", S_BOLD),
        Paragraph(f"La séance d'ouverture aura lieu le {rnd_date(-35)} à {random.randint(9,15)}h00.", S_BODY),
        sp(20),
        Paragraph("Le Président de la Commission des Marchés", S_RIGHT),
        Paragraph(rnd_name(), S_RIGHT),
        Paragraph("Cachet et signature : ___________________", S_RIGHT),
    ]
    doc.build(story)

def gen_formulaire(filepath):
    doc = make_doc(filepath)
    story = []
    story += [
        Paragraph(rnd_ministry(), S_HEADER),
        Paragraph(f"FORMULAIRE DE DEMANDE {rnd_ref()}", S_TITLE),
        hr(),
        Paragraph("INFORMATIONS PERSONNELLES", S_BOLD),
        sp(4),
    ]
    data = [
        ["Nom :", "___________________________", "Prénom :", "___________________________"],
        ["Date de naissance :", "___/___/______", "Lieu de naissance :", "_______________"],
        ["CIN n° :", "________________________", "Délivré le :", "_____________________"],
        ["Téléphone :", "________________", "Email :", "______________________________"],
    ]
    t = Table(data, colWidths=["25%","25%","25%","25%"])
    t.setStyle(TableStyle([
        ("FONTNAME",(0,0),(-1,-1),"Helvetica"),("FONTSIZE",(0,0),(-1,-1),9),
        ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
    ]))
    story.append(t)
    story += [
        sp(),
        Paragraph("Adresse complète :", S_BODY),
        Paragraph("_" * 80, S_SMALL),
        hr(),
        Paragraph("OBJET DE LA DEMANDE", S_BOLD),
        sp(4),
        Paragraph(f"Type de demande : {random.choice(['Inscription','Attestation','Bourse','Transfert','Certificat'])}", S_BODY),
        sp(4),
        Paragraph("Motif :", S_BODY),
        Paragraph("_" * 80, S_SMALL),
        Paragraph("_" * 80, S_SMALL),
        hr(),
        Paragraph("PIÈCES JOINTES", S_BOLD),
        Paragraph("☐ Copie CIN     ☐ Photo d'identité     ☐ Certificat de résidence", S_BODY),
        Paragraph("☐ Relevé de notes     ☐ Diplôme     ☐ Acte de naissance", S_BODY),
        hr(),
        Paragraph(f"Fait à _____________________, le {rnd_date()}", S_BODY),
        sp(20),
        Paragraph("Signature du demandeur :", S_RIGHT),
        Paragraph("___________________________", S_RIGHT),
        sp(10),
        Paragraph("Réservé à l'administration :", S_SMALL),
        Paragraph(f"Date de réception : ___/___/______   N° d'enregistrement : ___________", S_SMALL),
    ]
    doc.build(story)

def gen_td_tp(filepath):
    doc = make_doc(filepath)
    matiere = random.choice(MATIERES)
    story = []
    story += [
        Paragraph(rnd_school(), S_HEADER),
        Paragraph(f"Département Informatique", S_CENTER),
        hr(),
        Paragraph(f"TRAVAUX DIRIGÉS — {matiere.upper()}", S_TITLE),
        Paragraph(f"TD n°{random.randint(1,12)}  |  {rnd_date()}  |  Durée : {random.choice(['1h30','2h','1h'])}", S_CENTER),
        Paragraph(f"Enseignant : {rnd_name()}  |  Documents : {random.choice(['Autorisés','Non autorisés'])}", S_CENTER),
        hr(),
        Paragraph(f"EXERCICE 1 ({random.randint(3,8)} points)", S_BOLD),
        Paragraph(f"{random.choice(['Soit la liste L = [3, 7, 1, 9, 4]. Écrivez un algorithme qui :','Considérez la base de données et répondez aux questions :','On dispose d un graphe G = (V, E). Calculez :'])}", S_BODY),
        Paragraph(f"1. {random.choice(['Triez la liste par ordre croissant','Calculez la somme','Recherchez un élément','Affichez le résultat'])}", S_BODY),
        Paragraph(f"2. {random.choice(['Déterminez la complexité','Proposez une optimisation','Tracez le diagramme'])}", S_BODY),
        Paragraph(f"3. {random.choice(['Donnez un exemple d exécution','Analysez les cas limites','Justifiez votre réponse'])}", S_BODY),
        hr(),
        Paragraph(f"EXERCICE 2 ({random.randint(4,10)} points)", S_BOLD),
        Paragraph(f"{random.choice(['Implémentez en Python la structure de données suivante :','Résolvez le système d équations :','Modélisez le problème sous forme de graphe :'])}", S_BODY),
        Paragraph("a) Définissez les attributs nécessaires", S_BODY),
        Paragraph("b) Implémentez les méthodes principales", S_BODY),
        Paragraph("c) Testez avec l'exemple fourni", S_BODY),
        Paragraph("d) Discutez des améliorations possibles", S_BODY),
        hr(),
        Paragraph(f"EXERCICE 3 ({random.randint(2,4)} points) — Bonus", S_BOLD),
        Paragraph("Question de synthèse : reliez les concepts vus en cours à ce TD.", S_BODY),
        sp(20),
        Paragraph("Bon courage !", S_CENTER),
    ]
    doc.build(story)

def gen_emploi_du_temps(filepath):
    doc = make_doc(filepath)
    jours    = ["Lundi","Mardi","Mercredi","Jeudi","Vendredi"]
    creneaux = ["08h00-10h00","10h00-12h00","14h00-16h00","16h00-18h00"]
    story = []
    story += [
        Paragraph(rnd_school(), S_HEADER),
        Paragraph(f"EMPLOI DU TEMPS — Semestre {random.randint(1,6)}", S_TITLE),
        Paragraph(f"Filière : {random.choice(['L3 Informatique','M1 IA','DUT Info','BTS'])}  |  Groupe : {random.randint(1,4)}  |  2025-2026", S_CENTER),
        hr(),
    ]
    header = [""] + jours
    data   = [header]
    for c in creneaux:
        row = [c]
        for j in jours:
            if random.random() > 0.25:
                m = random.choice(MATIERES)[:12]
                s_num = f"S{random.randint(1,5)}{random.randint(0,9)}"
                row.append(f"{m}\n{s_num}")
            else:
                row.append("---")
        data.append(row)
    t = Table(data, colWidths=["18%","16.4%","16.4%","16.4%","16.4%","16.4%"])
    t.setStyle(TableStyle([
        ("FONTNAME",(0,0),(-1,-1),"Helvetica"),
        ("FONTSIZE",(0,0),(-1,-1),8),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("FONTNAME",(0,0),(0,-1),"Helvetica-Bold"),
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8f0fb")),
        ("BACKGROUND",(0,0),(0,-1),colors.HexColor("#e8f0fb")),
        ("GRID",(0,0),(-1,-1),0.5,colors.grey),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("TOPPADDING",(0,0),(-1,-1),5),
        ("BOTTOMPADDING",(0,0),(-1,-1),5),
    ]))
    story.append(t)
    story += [
        sp(),
        Paragraph(f"Chef de filière : {rnd_name()}", S_BODY),
        Paragraph(f"Mis à jour le : {rnd_date()}", S_BODY),
    ]
    doc.build(story)

def gen_rapport_pfa_pfe(filepath):
    doc = make_doc(filepath)
    story = []
    story += [
        Paragraph(rnd_school(), S_HEADER),
        Paragraph(f"Département {random.choice(['Informatique','Génie Logiciel','IA & Digital','Réseaux'])}", S_CENTER),
        hr(),
        Paragraph("RAPPORT DE PROJET DE FIN D'ÉTUDES (PFA/PFE)", S_TITLE),
        Paragraph("Année universitaire 2025-2026", S_CENTER),
        hr(),
        Paragraph(f"Titre : {random.choice(['Développement d une plateforme intelligente de gestion documentaire','Conception d un système de recommandation basé sur le Machine Learning','Mise en place d une architecture microservices pour une application web','Implémentation d un chatbot IA pour le service client'])}", S_BOLD),
        sp(),
        Paragraph(f"Réalisé par : {rnd_name()}", S_BODY),
        Paragraph(f"Encadrant académique : {rnd_name()}", S_BODY),
        Paragraph(f"Encadrant entreprise : {rnd_name()}", S_BODY),
        Paragraph(f"Entreprise d'accueil : {random.choice(['ENIAD Berkane','Maroc Telecom','OCP Group','Attijariwafa Bank'])}", S_BODY),
        Paragraph(f"Période : du {rnd_date(180)} au {rnd_date()}", S_BODY),
        hr(),
        Paragraph("RÉSUMÉ", S_BOLD),
        Paragraph("Ce rapport présente les travaux réalisés dans le cadre du Projet de Fin d'Études. L'objectif principal était de concevoir et développer une solution technique répondant aux besoins exprimés par l'entreprise d'accueil.", S_BODY),
        Paragraph("Les technologies utilisées incluent : Python, FastAPI, React, et des techniques avancées de traitement automatique du langage naturel (NLP).", S_BODY),
        hr(),
        Paragraph("PLAN DU RAPPORT", S_BOLD),
        Paragraph("Chapitre 1 : Introduction et contexte général", S_BODY),
        Paragraph("Chapitre 2 : État de l'art et étude bibliographique", S_BODY),
        Paragraph("Chapitre 3 : Analyse et spécification des besoins", S_BODY),
        Paragraph("Chapitre 4 : Conception et architecture du système", S_BODY),
        Paragraph("Chapitre 5 : Implémentation et tests", S_BODY),
        Paragraph("Chapitre 6 : Conclusion et perspectives", S_BODY),
        hr(),
        Paragraph("Jury de soutenance :", S_BOLD),
        Paragraph(f"Président : {rnd_name()}", S_BODY),
        Paragraph(f"Examinateur : {rnd_name()}", S_BODY),
        Paragraph(f"Encadrant : {rnd_name()}", S_BODY),
        sp(),
        Paragraph(f"Date de soutenance : {rnd_date(-30)}", S_RIGHT),
    ]
    doc.build(story)

# ── Main ───────────────────────────────────────────────────────

TYPES = {
    "rapport_etude":   gen_rapport_etude,
    "proces_verbal":   gen_proces_verbal,
    "decision_admin":  gen_decision_admin,
    "correspondance":  gen_correspondance,
    "contrat":         gen_contrat,
    "appel_offres":    gen_appel_offres,
    "formulaire":      gen_formulaire,
    "td_tp":           gen_td_tp,
    "emploi_du_temps": gen_emploi_du_temps,
    "rapport_pfa_pfe": gen_rapport_pfa_pfe,
}

def main():
    print(f"Génération de {DOCS_PER_TYPE} PDFs par type dans {OUTPUT_BASE}/\n")
    total = 0
    for doc_type, gen_fn in TYPES.items():
        folder = OUTPUT_BASE / doc_type
        folder.mkdir(parents=True, exist_ok=True)
        print(f"  📁 {doc_type:30s} → {DOCS_PER_TYPE} PDFs...")
        for i in range(DOCS_PER_TYPE):
            fp = folder / f"{doc_type}_{i+1:04d}.pdf"
            try:
                gen_fn(fp)
                total += 1
            except Exception as e:
                print(f"    ⚠️  Erreur {fp.name}: {e}")
        print(f"     ✅ {folder}")
    print(f"\n{'='*55}")
    print(f"TERMINÉ — {total} PDFs générés dans {OUTPUT_BASE}/")
    print(f"{'='*55}")
    print("\nDossiers créés :")
    for doc_type in TYPES:
        folder = OUTPUT_BASE / doc_type
        count  = len(list(folder.glob("*.pdf")))
        print(f"  {OUTPUT_BASE}/{doc_type:30s} {count} PDFs")

if __name__ == "__main__":
    main()
