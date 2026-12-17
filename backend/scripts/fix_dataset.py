"""
fix_dataset.py — Normalise les labels ET génère les docs manquants
Place ce fichier dans : backend/
Lance : python fix_dataset.py
"""

import json
import random
from pathlib import Path
from datetime import datetime, timedelta

JSONL = Path("ocr/ocr_output/classified.jsonl")
TARGET_PER_CLASS = 300  # docs à générer par classe manquante

# ── Normalisation des labels ───────────────────────────────────
NORMALIZE = {
    "attestation_certificat":  "attestation",
    "note_service_circulaire": "note_service",
    "decision_administrative": "decision_admin",
    "contrat_convention":      "contrat",
    "formulaire_demande":      "formulaire",
}

# ── Données aléatoires Maroc ───────────────────────────────────
VILLES     = ["Casablanca","Rabat","Fès","Marrakech","Agadir","Oujda",
               "Meknès","Tanger","Berkane","Kénitra","Salé","Tétouan"]
PRENOMS    = ["Mohammed","Ahmed","Fatima","Aicha","Youssef","Karim",
               "Sara","Nadia","Omar","Hassan","Laila","Rachid"]
NOMS       = ["Benali","Alami","Chakir","Idrissi","Mansouri","Berrada",
               "Tahiri","Naciri","Benomar","Filali","Chraibi","Ziani"]
MINISTERES = ["Ministère de l'Éducation Nationale",
               "Ministère de la Santé","Ministère de l'Intérieur",
               "Ministère des Finances","Ministère de la Justice",
               "Ministère de l'Enseignement Supérieur"]
ECOLES     = ["ENIAD Berkane","Université Cadi Ayyad","ENSA Oujda",
               "FST Fès","ENCG Agadir","EST Salé","ENSAM Meknès"]

def rnd_name():  return f"{random.choice(PRENOMS)} {random.choice(NOMS)}"
def rnd_city():  return random.choice(VILLES)
def rnd_ref():   return f"N°{random.randint(1,999):03d}/{datetime.now().year}"
def rnd_date(offset=0):
    d = datetime.now() - timedelta(days=random.randint(0,365)+offset)
    return d.strftime("%d/%m/%Y")
def rnd_ministry(): return random.choice(MINISTERES)
def rnd_school():   return random.choice(ECOLES)
def rnd_num():  return f"{random.randint(100,9999)}"

# ── Templates par type ─────────────────────────────────────────

def gen_rapport_etude():
    titre = random.choice(["Rapport d'étude","Étude de faisabilité",
                            "Rapport d'analyse","Étude de cas"])
    sujet = random.choice(["l'impact des TIC sur l'éducation",
                            "la digitalisation des services publics",
                            "l'analyse du marché de l'emploi",
                            "les systèmes d'information documentaire"])
    return f"""{rnd_school()}
Direction de la Recherche et des Études
{titre} {rnd_ref()}
Date : {rnd_date()}

Objet : Étude portant sur {sujet}

I. Introduction et contexte
La présente étude a été réalisée dans le cadre des travaux de recherche
menés par {rnd_school()}. Elle vise à analyser {sujet} et à proposer
des recommandations adaptées au contexte marocain.

II. Méthodologie adoptée
Notre approche méthodologique repose sur une revue bibliographique approfondie,
des entretiens semi-directifs avec {random.randint(10,50)} experts du domaine,
et une analyse quantitative des données collectées sur le terrain.

III. Résultats et analyse
Les résultats obtenus révèlent des tendances significatives. Sur les
{random.randint(100,500)} structures enquêtées, {random.randint(60,90)}%
ont exprimé un besoin urgent en matière de {sujet}.

IV. Recommandations
Au terme de cette étude, nous recommandons :
- Renforcer les capacités institutionnelles dans ce domaine
- Allouer les ressources nécessaires à la mise en œuvre
- Créer un comité de suivi et d'évaluation

V. Conclusion
Cette étude constitue un apport précieux pour les décideurs et les
praticiens souhaitant mieux comprendre {sujet}.

Rédigé par : {rnd_name()}
Date : {rnd_date()}
Visa : ___________________"""

def gen_proces_verbal():
    return f"""{rnd_ministry()}
{rnd_school()}

PROCÈS-VERBAL {rnd_ref()}
Réunion du {rnd_date()}

Présents :
- {rnd_name()}, Président de séance
- {rnd_name()}, Secrétaire
- {rnd_name()}, Membre
- {rnd_name()}, Membre
- {rnd_name()}, Membre

Ordre du jour :
1. Approbation du procès-verbal de la réunion précédente
2. Point sur l'avancement des projets en cours
3. Examen des dossiers soumis
4. Questions diverses

Déroulement de la séance :

Point 1 — Le procès-verbal de la séance précédente est approuvé à l'unanimité
après lecture et adoption des corrections proposées.

Point 2 — Le responsable des projets présente un bilan d'avancement.
{random.randint(70,95)}% des objectifs fixés ont été atteints à ce jour.
Des délais supplémentaires sont accordés pour les points restants.

Point 3 — Les dossiers soumis sont examinés un par un.
Après délibération, l'assemblée décide :
- Dossier A : Approuvé à l'unanimité
- Dossier B : Renvoyé pour complément d'information
- Dossier C : Approuvé à la majorité ({random.randint(3,7)} voix pour)

Point 4 — Aucune question diverse n'est soulevée.

La séance est levée à {random.randint(11,17)}h{random.choice(['00','15','30','45'])}.

Le Secrétaire                    Le Président
{rnd_name()}                     {rnd_name()}
___________________              ___________________"""

def gen_decision_admin():
    return f"""{rnd_ministry()}

DÉCISION {rnd_ref()}

Le Ministre / Directeur Général,

Vu la loi n°{random.randint(1,99)}-{random.randint(00,25):02d} relative à l'organisation administrative,
Vu le décret n°{random.randint(1,9)}-{random.randint(100,999)} du {rnd_date()},
Vu la demande formulée par {rnd_name()} en date du {rnd_date()},
Vu l'avis favorable de la commission compétente,

DÉCIDE :

Article Premier :
Est {random.choice(["nommé","affecté","autorisé","désigné"])} à compter du {rnd_date()},
Monsieur/Madame {rnd_name()}, {random.choice(["Ingénieur d'État","Administrateur","Technicien","Directeur"])},
au poste de {random.choice(["Chef de Service","Responsable de Division","Coordinateur","Chargé de mission"])}.

Article 2 :
La présente décision prend effet à compter de la date de signature.
Elle sera enregistrée et communiquée partout où besoin sera.

Article 3 :
Toutes dispositions antérieures contraires à la présente décision sont abrogées.

Fait à {rnd_city()}, le {rnd_date()}

Le Ministre / Directeur Général
{rnd_name()}
Cachet et signature : ___________________"""

def gen_correspondance():
    expediteur = rnd_name()
    destinataire = rnd_name()
    return f"""{rnd_ministry()}
{rnd_city()}, le {rnd_date()}

De : {expediteur}
     {random.choice(["Directeur","Chef de Service","Responsable","Coordinateur"])}

À : {destinataire}
    {random.choice(["Directeur Régional","Chef de Division","Responsable","Coordinateur"])}

Objet : {random.choice([
    "Transmission de documents",
    "Demande d'information",
    "Suite à votre courrier",
    "Invitation à une réunion",
    "Compte rendu de visite"
])}

Référence : {rnd_ref()}

Monsieur/Madame,

J'ai l'honneur de vous faire parvenir, ci-joint, {random.choice([
    "les documents relatifs au dossier sus-mentionné",
    "le rapport d'activité du trimestre écoulé",
    "les éléments demandés dans votre correspondance du",
    "les pièces justificatives requises"
])} {rnd_date()}.

Je vous serais reconnaissant(e) de bien vouloir {random.choice([
    "accuser réception du présent courrier",
    "prendre les dispositions nécessaires",
    "me faire parvenir votre avis dans les meilleurs délais",
    "examiner ce dossier en priorité"
])}.

Dans l'attente de votre retour, je reste à votre disposition pour
tout renseignement complémentaire.

Veuillez agréer, Monsieur/Madame, l'expression de mes salutations distinguées.

{expediteur}
Signature : ___________________
Cachet : ___________________"""

def gen_contrat():
    return f"""CONTRAT {rnd_ref()}

Entre les soussignés :

D'une part :
Nom/Raison sociale : {rnd_name()}
CIN/Registre : {random.randint(10000000,99999999)}
Adresse : {random.randint(1,200)}, Rue {rnd_name()}, {rnd_city()}
Ci-après dénommé « LE PRESTATAIRE »

D'autre part :
Nom/Raison sociale : {rnd_name()}
CIN/Registre : {random.randint(10000000,99999999)}
Adresse : {random.randint(1,200)}, Rue {rnd_name()}, {rnd_city()}
Ci-après dénommé « LE BÉNÉFICIAIRE »

Il a été convenu et arrêté ce qui suit :

ARTICLE 1 — OBJET DU CONTRAT
Le présent contrat a pour objet {random.choice([
    "la prestation de services informatiques",
    "la fourniture de matériel bureautique",
    "la réalisation de travaux de maintenance",
    "la mise à disposition de ressources humaines"
])}.

ARTICLE 2 — DURÉE
Le présent contrat est conclu pour une durée de {random.randint(6,24)} mois,
à compter du {rnd_date()} jusqu'au {rnd_date(365)}.

ARTICLE 3 — MONTANT ET CONDITIONS DE PAIEMENT
Le montant global du contrat est fixé à {random.randint(5000,500000):,} MAD TTC.
Le règlement s'effectuera par {random.choice(["virement bancaire","chèque","espèces"])}.

ARTICLE 4 — OBLIGATIONS DES PARTIES
Le PRESTATAIRE s'engage à exécuter les prestations dans les délais convenus.
Le BÉNÉFICIAIRE s'engage à fournir les informations nécessaires et à régler
les sommes dues aux échéances prévues.

ARTICLE 5 — RÉSILIATION
Le présent contrat peut être résilié par l'une ou l'autre des parties
moyennant un préavis de {random.randint(1,3)} mois.

Fait à {rnd_city()}, le {rnd_date()}, en deux exemplaires originaux.

LE PRESTATAIRE                    LE BÉNÉFICIAIRE
{rnd_name()}                      {rnd_name()}
Signature : ___________           Signature : ___________"""

def gen_appel_offres():
    return f"""{rnd_ministry()}

APPEL D'OFFRES OUVERT {rnd_ref()}

Objet : {random.choice([
    "Acquisition de matériel informatique",
    "Travaux d'aménagement et de rénovation",
    "Services de nettoyage et d'entretien",
    "Fourniture de consommables de bureau",
    "Prestation de services de gardiennage"
])}

Montant estimé : {random.randint(50000,5000000):,} MAD TTC

AVIS D'APPEL D'OFFRES

La {rnd_school()} lance un appel d'offres ouvert pour la réalisation
des prestations citées ci-dessus.

Conditions de participation :
Les soumissionnaires doivent fournir :
1. Une copie légalisée du registre de commerce
2. L'attestation fiscale en cours de validité
3. L'attestation CNSS en cours de validité
4. Le cautionnement provisoire de {random.randint(1,3)}% du montant estimé
5. Le dossier technique avec références similaires

Retrait du cahier des charges :
Le cahier des charges peut être retiré auprès de {rnd_school()}
contre paiement de {random.randint(100,500)} MAD non remboursables.

Dépôt des offres :
Les offres doivent être déposées avant le {rnd_date(-30)} à {random.randint(8,16)}h00.

Séance d'ouverture des plis :
La séance d'ouverture des plis aura lieu le {rnd_date(-35)}
à {random.randint(9,15)}h00 au siège de {rnd_school()}.

Le Président de la Commission des Marchés
{rnd_name()}
Cachet et signature : ___________________"""

def gen_formulaire():
    return f"""FORMULAIRE DE DEMANDE {rnd_ref()}
{rnd_ministry()}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
INFORMATIONS PERSONNELLES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Nom : ___________________________  Prénom : ___________________________
Date de naissance : ___/___/______  Lieu de naissance : _________________
CIN n° : ________________________  Délivré le : _______________________
Adresse : _______________________________________________________________
Ville : _________________________  Code postal : _______________________
Téléphone : _________________  Email : _________________________________

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
OBJET DE LA DEMANDE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Type de demande :
☐ {random.choice(["Inscription","Réinscription","Transfert","Équivalence"])}
☐ {random.choice(["Attestation","Certificat","Diplôme","Relevé de notes"])}
☐ {random.choice(["Bourse","Aide sociale","Logement","Transport"])}

Motif : ________________________________________________________________
________________________________________________________________________

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PIÈCES JOINTES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

☐ Copie CIN          ☐ Photo d'identité      ☐ Certificat de résidence
☐ Relevé de notes    ☐ Diplôme               ☐ Acte de naissance

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SIGNATURE ET DATE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Fait à _____________________, le ___/___/______

Signature du demandeur :                  Cachet et visa :
___________________________               ___________________________

Réservé à l'administration :
Date de réception : ___/___/______   N° d'enregistrement : ___________
Traité par : _______________________  Date de réponse : ___/___/______"""

def gen_td_tp():
    matiere = random.choice(["Algorithmique","Bases de données","Réseaux",
                              "Programmation Python","Intelligence Artificielle",
                              "Mathématiques","Statistiques","Physique"])
    return f"""{rnd_school()}
Département Informatique / Sciences

TRAVAUX DIRIGÉS — {matiere.upper()}
TD n°{random.randint(1,12)} — {rnd_date()}
Durée : {random.choice(["1h30","2h","1h"])}  Documents autorisés : {random.choice(["Oui","Non"])}

Enseignant : {rnd_name()}
Filière : {random.choice(["L3 Info","M1 IA","DUT Info","DEUST"])}  Groupe : {random.randint(1,6)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXERCICE 1 ({random.randint(3,8)} points)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{random.choice([
    "Soit la liste L = [3, 7, 1, 9, 4, 6, 2]. Écrivez un algorithme qui :",
    "Considérez la base de données suivante et répondez aux questions :",
    "On dispose d'un graphe G = (V, E). Calculez :",
    "Écrivez une fonction Python qui prend en paramètre"
])}
1. {random.choice(["Trie la liste par ordre croissant","Calcule la somme","Recherche un élément","Affiche le résultat"])}
2. {random.choice(["Déterminez la complexité","Proposez une optimisation","Tracez le diagramme","Vérifiez la correction"])}
3. {random.choice(["Donnez un exemple d'exécution","Analysez les cas limites","Concluez","Justifiez votre réponse"])}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXERCICE 2 ({random.randint(4,10)} points)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{random.choice([
    "Implémentez en Python la structure de données suivante :",
    "Résolvez le système d'équations suivant :",
    "Analysez le protocole réseau et répondez :",
    "Modélisez le problème sous forme de graphe :"
])}
a) {random.choice(["Définissez les attributs nécessaires","Initialisez la structure","Posez les hypothèses"])}
b) {random.choice(["Implémentez les méthodes principales","Résolvez par substitution","Proposez un algorithme"])}
c) {random.choice(["Testez avec l'exemple fourni","Vérifiez la solution","Calculez la complexité"])}
d) {random.choice(["Discutez des améliorations possibles","Généralisez le résultat","Concluez"])}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXERCICE 3 ({random.randint(2,6)} points) — Bonus
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{random.choice([
    "Question de synthèse : reliez les concepts vus en cours à ce TD.",
    "Problème ouvert : proposez une extension du problème précédent.",
    "Application : donnez un exemple concret d'utilisation en entreprise."
])}

Bon courage !"""

def gen_emploi_du_temps():
    jours = ["Lundi","Mardi","Mercredi","Jeudi","Vendredi","Samedi"]
    creneaux = ["08h-10h","10h-12h","14h-16h","16h-18h"]
    matieres = ["Algorithmique","Réseaux","BDD","IA","Maths","Anglais",
                 "POO","Systèmes","Probabilités","Stage"]
    salles   = [f"S{random.randint(1,5)}{random.randint(0,9):02d}" 
                for _ in range(20)]
    
    header = f"""{rnd_school()}
EMPLOI DU TEMPS — Semestre {random.randint(1,6)}
Filière : {random.choice(["L3 Informatique","M1 IA","DUT Info","BTS"])}
Groupe : {random.randint(1,4)}  |  Année : 2025-2026

"""
    table = f"{'':15s}" + "".join(f"{j:12s}" for j in jours[:5]) + "\n"
    table += "─" * 75 + "\n"
    for c in creneaux:
        table += f"{c:15s}"
        for j in jours[:5]:
            if random.random() > 0.25:
                m = random.choice(matieres)
                s = random.choice(salles)
                table += f"{m[:8]:8s}/{s:5s}"
            else:
                table += f"{'---':13s}"
        table += "\n"
    
    return header + table + f"""
Enseignants responsables :
- {rnd_name()} — {random.choice(matieres)}
- {rnd_name()} — {random.choice(matieres)}
- {rnd_name()} — {random.choice(matieres)}

Salle de permanence : {random.choice(salles)}
Chef de filière : {rnd_name()}
Mis à jour le : {rnd_date()}"""

def gen_rapport_pfa_pfe():
    return f"""{rnd_school()}
Département {random.choice(["Informatique","Génie Logiciel","IA & Digital","Réseaux"])}

RAPPORT DE PROJET DE FIN D'ÉTUDES (PFA/PFE)
Année universitaire 2025-2026

Titre : {random.choice([
    "Développement d'une plateforme intelligente de gestion documentaire",
    "Conception d'un système de recommandation basé sur le Machine Learning",
    "Mise en place d'une architecture microservices pour une application web",
    "Implémentation d'un chatbot IA pour le service client"
])}

Réalisé par : {rnd_name()}
Encadrant académique : {rnd_name()}
Encadrant entreprise : {rnd_name()}

Entreprise d'accueil : {random.choice([
    "ENIAD Berkane","Maroc Telecom","OCP Group",
    "Attijariwafa Bank","CIH Bank","Lydec"
])}
Période : du {rnd_date(180)} au {rnd_date()}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RÉSUMÉ
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Ce rapport présente les travaux réalisés dans le cadre du Projet de Fin
d'Études effectué au sein de l'entreprise. L'objectif principal était de
concevoir et développer une solution technique répondant aux besoins exprimés.

Les technologies utilisées incluent : Python, FastAPI, React, et des
techniques avancées de traitement automatique du langage naturel (NLP).

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PLAN DU RAPPORT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Chapitre 1 : Introduction et contexte général
Chapitre 2 : État de l'art et étude bibliographique
Chapitre 3 : Analyse et spécification des besoins
Chapitre 4 : Conception et architecture du système
Chapitre 5 : Implémentation et tests
Chapitre 6 : Conclusion et perspectives

Mots-clés : NLP, Machine Learning, API REST, Base de données, Analyse

Jury de soutenance :
- Président : {rnd_name()}
- Examinateur : {rnd_name()}
- Encadrant : {rnd_name()}

Date de soutenance : {rnd_date(-30)}"""

# ── Mapping type → fonction génératrice ───────────────────────
GENERATORS = {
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

CATEGORIE = {
    "rapport_etude":   "rapports",
    "proces_verbal":   "rapports",
    "decision_admin":  "administratif",
    "correspondance":  "administratif",
    "contrat":         "administratif",
    "appel_offres":    "administratif",
    "formulaire":      "administratif",
    "td_tp":           "pedagogique",
    "emploi_du_temps": "pedagogique",
    "rapport_pfa_pfe": "pedagogique",
}

# ── Main ───────────────────────────────────────────────────────

def main():
    from collections import Counter

    # Lire le dataset actuel
    existing = []
    with open(JSONL, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line: continue
            try:
                doc = json.loads(line)
                # Normaliser le label
                old = doc.get("predicted_type") or doc.get("doc_type") or "autre"
                new = NORMALIZE.get(old, old)
                doc["predicted_type"] = new
                doc["doc_type"]       = new
                existing.append(doc)
            except:
                continue

    counts = Counter(d["predicted_type"] for d in existing)
    print(f"Dataset après normalisation : {len(existing)} docs")
    print()

    # Générer les docs manquants
    new_docs = []
    for doc_type, gen_fn in GENERATORS.items():
        current = counts.get(doc_type, 0)
        needed  = max(0, TARGET_PER_CLASS - current)
        if needed == 0:
            print(f"  ✅ {doc_type:30s} {current:5d} docs — OK")
            continue
        print(f"  🔧 {doc_type:30s} {current:5d} docs → génère {needed}...")
        for _ in range(needed):
            text = gen_fn()
            new_docs.append({
                "text":             text,
                "extracted_text":   text,
                "predicted_type":   doc_type,
                "doc_type":         doc_type,
                "categorie":        CATEGORIE[doc_type],
                "confidence":       "high",
                "language_detected":"fr",
                "source":           "synthetic_generated",
                "char_count":       len(text),
            })

    # Écrire le nouveau fichier
    all_docs = existing + new_docs
    random.shuffle(all_docs)

    with open(JSONL, "w", encoding="utf-8") as f:
        for doc in all_docs:
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")

    # Rapport final
    final_counts = Counter(d["predicted_type"] for d in all_docs)
    print(f"\n{'='*55}")
    print(f"DATASET FINAL : {len(all_docs)} docs, {len(final_counts)} classes")
    print(f"{'='*55}")
    for label, n in sorted(final_counts.items(), key=lambda x: -x[1]):
        status = "✅" if n >= 100 else "⚠️ " if n >= 10 else "❌"
        bar = "█" * (n // 50)
        print(f"  {status} {label:30s} {n:5d}  {bar}")
    print(f"\nPrêt pour l'entraînement !")
    print(f"Lance : python ocr/classify_ml.py --train --data ocr/ocr_output/classified.jsonl")


if __name__ == "__main__":
    main()
PYEOF