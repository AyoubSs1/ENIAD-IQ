"""
STAGE 4 — Document Classification (keyword-based, instant)
17 categories matching the Ollama version — no API, no Ollama needed.
"""

import re

CATEGORIES = [
    # Rapports & CR
    "rapport_activite",
    "rapport_etude",
    "compte_rendu",
    "proces_verbal",
    # Administratif officiel
    "note_service_circulaire",
    "decision_administrative",
    "correspondance_officielle",
    "attestation_certificat",
    "contrat_convention",
    "appel_offres",
    "formulaire_demande",
    "facture",
    # Pedagogique (ENIAD)
    "cours_polycope",
    "td_tp",
    "sujet_examen",
    "rapport_pfa_pfe",
    "emploi_du_temps",
    # Non classifie
    "autre",
]

# ── Rules ─────────────────────────────────────────────────────────────────────
# (predicted_type, categorie_group, [patterns])
RULES = [
    # ── Rapports & CR ──────────────────────────────────────────────────────
    ("rapport_activite", "rapports_cr", [
        r"rapport\s+d.activit[eé]",
        r"bilan\s+(annuel|semestriel|mensuel)",
        r"activités\s+réalisées",
        r"indicateurs\s+de\s+performance",
        r"période\s+(couverte|de\s+référence)",
        r"réalisations\s+(de\s+l.année|du\s+semestre)",
    ]),
    ("rapport_etude", "rapports_cr", [
        r"rapport\s+(d.[eé]tude|technique|final|d.analyse)",
        r"table\s+des\s+matières",
        r"introduction\s+générale",
        r"conclusion\s+générale",
        r"bibliographie",
        r"résumé\s*:",
        r"abstract\s*:",
    ]),
    ("compte_rendu", "rapports_cr", [
        r"compte[- ]rendu",
        r"r[eé]union\s+(du|de\s+la|d.)",
        r"participants\s*:",
        r"points\s+abord[eé]s",
        r"décisions\s+prises",
        r"ordre\s+du\s+jour",
        r"prochaine\s+réunion",
    ]),
    ("proces_verbal", "rapports_cr", [
        r"proc[eè]s[- ]verbal",
        r"p\.?v\.?\s+(de\s+la\s+r[eé]union|n°)",
        r"séance\s+du\s+\d",
        r"ont\s+été\s+présents",
        r"après\s+délibération",
        r"adopté\s+à\s+(l.unanimité|la\s+majorité)",
    ]),

    # ── Administratif officiel ─────────────────────────────────────────────
    ("note_service_circulaire", "administratif", [
        r"note\s+de\s+service",
        r"circulaire\s+n°",
        r"objet\s*:",
        r"à\s+l.attention",
        r"ministère",
        r"direction\s+régionale",
        r"réf\s*:",
    ]),
    ("decision_administrative", "administratif", [
        r"décision\s+n°",
        r"arrêté\s+(n°|ministériel)",
        r"vu\s+le\s+(dahir|décret|code)",
        r"article\s+\d+",
        r"est\s+nommé",
        r"est\s+autorisé",
        r"prend\s+effet",
    ]),
    ("correspondance_officielle", "administratif", [
        r"monsieur\s+le\s+(directeur|président|ministre)",
        r"madame\s+la\s+(directrice|présidente)",
        r"j.ai\s+l.honneur",
        r"veuillez\s+agréer",
        r"salutations\s+distinguées",
        r"sous\s+couvert\s+de",
        r"en\s+réponse\s+à\s+votre",
    ]),
    ("attestation_certificat", "administratif", [
        r"attestation\s+(de|d.)",
        r"certifi[ée]\s+que",
        r"le\s+présent\s+(document|certificat)",
        r"délivr[eé]e?\s+(à|par)",
        r"inscrit[e]?\s+(en|à)",
        r"cachet\s+(et\s+)?signature",
        r"délivré\s+pour\s+servir",
    ]),
    ("contrat_convention", "administratif", [
        r"contrat\s+(de|d.)",
        r"convention\s+(de|d.|entre)",
        r"entre\s+les\s+soussignés",
        r"clause\s+\d+",
        r"durée\s+du\s+contrat",
        r"résiliation",
        r"signé\s+(le|à)",
    ]),
    ("appel_offres", "administratif", [
        r"appel\s+d.offres",
        r"cahier\s+des\s+(charges|clauses)",
        r"soumissionnaire",
        r"offre\s+technique",
        r"offre\s+financière",
        r"dossier\s+de\s+candidature",
        r"date\s+limite\s+de\s+dépôt",
    ]),
    ("formulaire_demande", "administratif", [
        r"formulaire\s+(de|d.)",
        r"demande\s+de\s+(bourse|stage|inscription|congé)",
        r"nom\s+et\s+prénom\s*:",
        r"n°\s+(cin|cne|apogee)",
        r"à\s+compléter",
        r"case\s+à\s+cocher",
        r"signature\s+du\s+demandeur",
    ]),
    ("facture", "administratif", [
        r"facture\s*fiscale",
        r"facture\s*n[o°#]?",
        r"invoice\s*#",
        r"net\s*[àa]\s*payer",
        r"montant\s*ttc",
        r"total\s*mad",
        r"due\s*date",
        r"invoice\s*date",
        r"tax\s*id",
        r"tax\s*\(\d+\s*%\)",
        r"tva\s*\d+\s*%",
        r"total\s*ht",
        r"subtotal",
        r"prix\s*unitaire|unit\s*price",
        r"règlement|payment",
        r"échéance|due",
        r"discount|remise",
        r"qty|quantit[eé]",
    ]),

    # ── Pedagogique ────────────────────────────────────────────────────────
    ("cours_polycope", "pedagogique", [
        r"chapitre\s+\d",
        r"objectifs?\s+(du\s+cours|pédagogiques?)",
        r"définition\s*:",
        r"théorème",
        r"remarque\s*:",
        r"cours\s+(magistral|de\s+\w+)",
        r"plan\s+du\s+cours",
    ]),
    ("td_tp", "pedagogique", [
        r"travaux?\s+dirig[eé]s?",
        r"travaux?\s+pratiques?",
        r"\bt\.?d\.?\b",
        r"\bt\.?p\.?\b",
        r"exercice\s+\d",
        r"correction\s+de\s+l.exercice",
        r"manipul[ae](r|tion)",
    ]),
    ("sujet_examen", "pedagogique", [
        r"sujet\s+(d.examen|de\s+contr[oô]le)",
        r"dur[eé]e\s*:\s*\d",
        r"documents?\s+(autoris[eé]s?|interdits?)",
        r"question\s+\d",
        r"barème",
        r"note\s+sur\s+\d+",
        r"session\s+(normale|de\s+rattrapage)",
    ]),
    ("rapport_pfa_pfe", "pedagogique", [
        r"mémoire\s+(de|d.|fin)",
        r"projet\s+de\s+fin\s+(d.|d'[eé]tudes?)",
        r"\bp\.?f\.?[ae]\.?\b",
        r"encadrant\s*:",
        r"soutenu\s+(le|devant)",
        r"jury\s*:",
        r"remerciements",
    ]),
    ("emploi_du_temps", "pedagogique", [
        r"emploi\s+du\s+temps",
        r"planning\s+(des\s+cours|hebdomadaire|semestriel)",
        r"lundi|mardi|mercredi|jeudi|vendredi|samedi",
        r"\d{1,2}h\d{2}\s*[-–]\s*\d{1,2}h\d{2}",
        r"amphi|salle\s+\w+",
        r"semaine\s+\d+",
    ]),
]

CATEGORIE_MAP = {rule[0]: rule[1] for rule in RULES}


def classify(text: str) -> dict:
    """
    Classify a document from its extracted text.
    Returns predicted_type, predicted_categorie, confidence, scores.
    """
    if not text or len(text.strip()) < 30:
        return {
            "predicted_type":      "autre",
            "predicted_categorie": "unknown",
            "confidence":          "low",
            "scores":              {},
        }

    text_lower = text.lower()
    scores = {}

    for doc_type, _, patterns in RULES:
        score = sum(1 for p in patterns if re.search(p, text_lower))
        if score > 0:
            scores[doc_type] = score

    if not scores:
        return {
            "predicted_type":      "autre",
            "predicted_categorie": "unknown",
            "confidence":          "low",
            "scores":              {},
        }

    best_type  = max(scores, key=scores.get)
    best_score = scores[best_type]
    n_patterns = next(len(r[2]) for r in RULES if r[0] == best_type)
    ratio      = best_score / max(n_patterns, 1)

    if best_score >= 3 or ratio >= 0.4:
        confidence = "high"
    elif best_score == 2 or ratio >= 0.2:
        confidence = "medium"
    else:
        confidence = "low"

    return {
        "predicted_type":      best_type,
        "predicted_categorie": CATEGORIE_MAP.get(best_type, "unknown"),
        "confidence":          confidence,
        "scores":              scores,
    }


# ── Batch mode ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import json, argparse, time
    from pathlib import Path

    INPUT_FILE  = Path("ocr_output/dataset.jsonl")
    OUTPUT_FILE = Path("ocr_output/classified.jsonl")
    REPORT_FILE = Path("logs/classification_report.json")

    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", default="", help="Filter by language (fr, en, ar)")
    parser.add_argument("--eval", action="store_true", help="Compare vs stage3 labels")
    args = parser.parse_args()

    if not INPUT_FILE.exists():
        print(f"ERROR: {INPUT_FILE} not found. Run stage3_ocr.py first.")
        raise SystemExit(1)

    records = []
    with open(INPUT_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    if args.lang:
        records = [r for r in records if r.get("language_detected") == args.lang]

    print(f"\nStage 4 — Classifying {len(records)} documents (keyword mode)...")
    print("=" * 60)

    start = time.time()
    conf_counts, type_counts = {}, {}
    correct, total_labeled   = 0, 0

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        for rec in records:
            pred    = classify(rec.get("text", ""))
            out_rec = {**rec, **pred}
            out.write(json.dumps(out_rec, ensure_ascii=False) + "\n")
            conf_counts[pred["confidence"]]     = conf_counts.get(pred["confidence"], 0) + 1
            type_counts[pred["predicted_type"]] = type_counts.get(pred["predicted_type"], 0) + 1
            if args.eval and rec.get("doc_type") and rec["doc_type"] != "unknown":
                total_labeled += 1
                if pred["predicted_type"] == rec["doc_type"]:
                    correct += 1

    elapsed = round(time.time() - start, 2)
    report  = {
        "total":         len(records),
        "by_confidence": conf_counts,
        "by_type":       type_counts,
        "elapsed_s":     elapsed,
    }
    if args.eval and total_labeled:
        acc = round(correct / total_labeled * 100, 1)
        report["accuracy"] = f"{acc}% ({correct}/{total_labeled})"
        print(f"\n  Accuracy: {acc}%")

    REPORT_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"DONE in {elapsed}s")
    for t, n in sorted(type_counts.items(), key=lambda x: -x[1]):
        print(f"  {t:30s} {n}")
    print(f"\nOutput → {OUTPUT_FILE}")