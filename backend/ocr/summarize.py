"""
backend/ocr/summarize.py — Résumé automatique
Primaire : mT5 (csebuetnlp/mT5_multilingual_XLSum) — résumé abstractif
Fallback : TextRank + TF-IDF (zero dependance lourde, zero GPU)

mT5 est chargé en singleton (une seule fois, au premier appel) et utilise le
GPU si disponible. En cas d'échec (modèle indisponible, OOM, etc.), on retombe
automatiquement sur l'ancien moteur TextRank — jamais d'exception remontée
à l'appelant (routes/documents.py).

Usage CLI (depuis backend/):
  python ocr/summarize.py --text "Texte long..."
  python ocr/summarize.py --file mon_doc.txt
  python ocr/summarize.py --file mon_doc.txt --sentences 5
"""

import re
import math
import argparse
from collections import Counter
from typing import Optional


# ─── Stopwords français ────────────────────────────────────────

STOPWORDS_FR = {
    "le","la","les","un","une","des","du","de","d","l","au","aux",
    "ce","cet","cette","ces","mon","ma","mes","ton","ta","tes","son",
    "sa","ses","notre","nos","votre","vos","leur","leurs",
    "je","tu","il","elle","nous","vous","ils","elles","on",
    "me","te","se","lui","y","en","que","qui","quoi","dont","ou",
    "et","mais","ou","donc","or","ni","car","si","est","sont",
    "a","à","au","par","pour","sur","sous","dans","entre","avec",
    "sans","avant","apres","après","pendant","depuis","jusqu","vers",
    "ici","là","plus","moins","très","bien","aussi","encore","toujours",
    "jamais","souvent","parfois","peut","être","avoir","faire","dit",
    "fait","été","ainsi","dont","comme","tout","tous","toute","toutes",
    "autre","autres","même","mêmes","tel","tels","telle","telles",
    "selon","afin","lors","dès","dès","cela","celui","celle","ceux",
    "celle","lorsque","lorsqu","quand","alors","ensuite","enfin",
    "notamment","notamment","cependant","toutefois","néanmoins",
    "article","alinéa","paragraphe","objet","sujet","ci","dessus",
    "ci-dessus","ci-dessous","ledit","ladite","lesdits","lesdites",
    "susmentionné","présent","présente","présents","présentes",
}


# ─── Preprocessing ────────────────────────────────────────────

def clean_text(text: str) -> str:
    """Nettoie le texte OCR avant résumé."""
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[-=_]{4,}', ' ', text)
    text = re.sub(r'(?i)(page\s*\d+\s*/\s*\d+|-\s*\d+\s*-)', '', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return text.strip()


def split_sentences(text: str) -> list[str]:
    """Découpe le texte en phrases."""
    # Découpe sur . ! ? suivi d'espace+majuscule, ou sur \n\n
    pattern = r'(?<=[.!?])\s+(?=[A-ZÁÀÂÉÈÊËÎÏÔÙÛÜ])|(?<=\n)\n+'
    sentences = re.split(pattern, text)
    # Nettoyer et filtrer
    result = []
    for s in sentences:
        s = s.strip()
        words = s.split()
        if len(words) >= 6:   # phrase trop courte → ignorée
            result.append(s)
    return result


def tokenize(sentence: str) -> list[str]:
    """Tokenise et supprime stopwords."""
    words = re.findall(r'\b[a-zA-ZÀ-ÿ]{3,}\b', sentence.lower())
    return [w for w in words if w not in STOPWORDS_FR]


# ─── TF-IDF maison ────────────────────────────────────────────

def compute_tfidf(sentences: list[str]) -> list[dict]:
    """Calcule TF-IDF pour chaque phrase."""
    tokenized = [tokenize(s) for s in sentences]
    N = len(sentences)

    # IDF
    df = Counter()
    for tokens in tokenized:
        for w in set(tokens):
            df[w] += 1
    idf = {w: math.log((N + 1) / (c + 1)) + 1 for w, c in df.items()}

    # TF-IDF vecteurs
    vectors = []
    for tokens in tokenized:
        if not tokens:
            vectors.append({})
            continue
        tf = Counter(tokens)
        total = len(tokens)
        vec = {w: (cnt / total) * idf.get(w, 1) for w, cnt in tf.items()}
        vectors.append(vec)

    return vectors


def cosine_similarity(v1: dict, v2: dict) -> float:
    """Similarité cosinus entre deux vecteurs TF-IDF."""
    if not v1 or not v2:
        return 0.0
    common = set(v1) & set(v2)
    if not common:
        return 0.0
    dot     = sum(v1[w] * v2[w] for w in common)
    norm1   = math.sqrt(sum(x**2 for x in v1.values()))
    norm2   = math.sqrt(sum(x**2 for x in v2.values()))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)


# ─── TextRank ─────────────────────────────────────────────────

def textrank(sentences: list[str], damping: float = 0.85,
             iterations: int = 30) -> list[float]:
    """
    Implémentation TextRank basée sur similarité TF-IDF entre phrases.
    Retourne un score par phrase.
    """
    n = len(sentences)
    if n == 0:
        return []
    if n == 1:
        return [1.0]

    vectors = compute_tfidf(sentences)

    # Matrice de similarité
    sim = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                sim[i][j] = cosine_similarity(vectors[i], vectors[j])

    # Normaliser chaque ligne
    for i in range(n):
        row_sum = sum(sim[i])
        if row_sum > 0:
            sim[i] = [x / row_sum for x in sim[i]]

    # PageRank iteratif
    scores = [1.0 / n] * n
    for _ in range(iterations):
        new_scores = []
        for i in range(n):
            rank = (1 - damping) / n
            rank += damping * sum(sim[j][i] * scores[j] for j in range(n))
            new_scores.append(rank)
        scores = new_scores

    return scores


# ─── Position bonus ───────────────────────────────────────────

def position_bonus(idx: int, total: int) -> float:
    """
    Bonus de position : les premières et dernières phrases
    d'un doc administratif sont souvent importantes.
    """
    if total <= 1:
        return 1.0
    # Première phrase → bonus max
    if idx == 0:
        return 1.4
    # Dernières phrases → léger bonus
    if idx >= total - 2:
        return 1.1
    # Phrases du milieu → neutre
    return 1.0


# ─── mT5 (abstractif) ──────────────────────────────────────────

MT5_MODEL_NAME = "csebuetnlp/mT5_multilingual_XLSum"

DOC_TYPE_CONFIG = {
    "formulaire":        {"max_new_tokens": 60,  "min_new_tokens": 15},
    "emploi_du_temps":   {"max_new_tokens": 60,  "min_new_tokens": 15},
    "attestation":       {"max_new_tokens": 80,  "min_new_tokens": 20},
    "facture":           {"max_new_tokens": 80,  "min_new_tokens": 20},
    "note_service":      {"max_new_tokens": 120, "min_new_tokens": 30},
    "decision_admin":    {"max_new_tokens": 120, "min_new_tokens": 30},
    "correspondance":    {"max_new_tokens": 120, "min_new_tokens": 30},
    "contrat":           {"max_new_tokens": 120, "min_new_tokens": 30},
    "appel_offres":      {"max_new_tokens": 120, "min_new_tokens": 30},
    "compte_rendu":      {"max_new_tokens": 150, "min_new_tokens": 40},
    "proces_verbal":     {"max_new_tokens": 150, "min_new_tokens": 40},
    "sujet_examen":      {"max_new_tokens": 100, "min_new_tokens": 25},
    "td_tp":             {"max_new_tokens": 100, "min_new_tokens": 25},
    "cours_polycope":    {"max_new_tokens": 130, "min_new_tokens": 35},
    "rapport_activite":  {"max_new_tokens": 200, "min_new_tokens": 60},
    "rapport_etude":     {"max_new_tokens": 200, "min_new_tokens": 60},
    "rapport_pfa_pfe":   {"max_new_tokens": 180, "min_new_tokens": 50},
    "autre":             {"max_new_tokens": 120, "min_new_tokens": 30},
}
DEFAULT_CONFIG = {"max_new_tokens": 120, "min_new_tokens": 20}   # Ayoub's resume_mt5.py defaults

DOC_TYPE_PROMPTS = {
    "facture":          "Résume cette facture : montant, client, date.",
    "contrat":          "Résume ce contrat : parties, objet, durée, montant.",
    "rapport_activite": "Résume ce rapport d'activité : période, réalisations, résultats.",
    "rapport_etude":    "Résume cette étude : problématique, méthode, conclusions.",
    "note_service":     "Résume cette note de service : objet, destinataires, instructions.",
    "compte_rendu":     "Résume ce compte-rendu : date, participants, décisions prises.",
    "sujet_examen":     "Résume ce sujet d'examen : matière, durée, thèmes abordés.",
    "cours_polycope":   "Résume ce cours : titre, concepts principaux enseignés.",
    "attestation":      "Résume cette attestation : bénéficiaire, objet, date.",
    "appel_offres":     "Résume cet appel d'offres : objet, montant estimé, délai.",
    "proces_verbal":    "Résume ce procès-verbal : date, participants, décisions.",
    "rapport_pfa_pfe":  "Résume ce rapport PFA/PFE : titre, objectif, technologies, résultats.",
    "formulaire":       "Résume ce formulaire : type de demande, informations principales.",
    "td_tp":            "Résume ce TD/TP : matière, objectifs, exercices principaux.",
}


def build_prompt(text: str, doc_type: str = "autre") -> str:
    """Même mise en page multi-lignes que resume_mt5.py (Ayoub), mais doc_type-aware
    via DOC_TYPE_PROMPTS au lieu d'une instruction générique fixe."""
    instruction = DOC_TYPE_PROMPTS.get(doc_type, "Résume ce document administratif en français.")
    return f"""
{instruction}

Document:
{text}

Résumé:
"""


def _apply_max_chars(summary: str, max_chars: Optional[int]) -> str:
    if not max_chars or len(summary) <= max_chars:
        return summary
    truncated = summary[:max_chars]
    last_dot  = truncated.rfind(".")
    if last_dot > max_chars // 2:
        return truncated[:last_dot + 1]
    return truncated.rstrip() + "..."

_mt5_tokenizer = None
_mt5_model     = None
_mt5_device    = None


def _load_mt5():
    """Charge le modèle/tokenizer mT5 une seule fois (singleton)."""
    global _mt5_tokenizer, _mt5_model, _mt5_device
    if _mt5_model is not None:
        return _mt5_tokenizer, _mt5_model, _mt5_device

    import torch
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

    # Même chargement que backend/summarize/resume_mt5.py (Ayoub)
    _mt5_tokenizer = AutoTokenizer.from_pretrained(MT5_MODEL_NAME)
    _mt5_model     = AutoModelForSeq2SeqLM.from_pretrained(MT5_MODEL_NAME)
    _mt5_device    = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    _mt5_model     = _mt5_model.to(_mt5_device)
    assert _mt5_tokenizer is not None and _mt5_model is not None
    return _mt5_tokenizer, _mt5_model, _mt5_device


def _summarize_mt5(text: str, n_sentences: int = 3, doc_type: str = "autre", max_chars: Optional[int] = None) -> dict:
    """Résumé abstractif via mT5. Lève une exception si le modèle échoue."""
    import torch

    tokenizer, model, device = _load_mt5()
    assert tokenizer is not None and model is not None

    # Scale max_new_tokens based on max_chars — otherwise mT5's fixed per-doc-type
    # token budget (e.g. 120) caps the summary well below whatever max_chars the
    # user picked, so the slider had no visible effect.
    if max_chars:
        max_new_tokens = min(max(max_chars // 4, 30), 400)   # ~4 chars/token
        min_new_tokens = min(max_chars // 8, max_new_tokens - 10)
    else:
        config = DOC_TYPE_CONFIG.get(doc_type, DEFAULT_CONFIG)
        max_new_tokens = config["max_new_tokens"]
        min_new_tokens = config["min_new_tokens"]

    cleaned   = clean_text(text[:20_000])
    sentences = split_sentences(cleaned)
    prompt    = build_prompt(cleaned, doc_type)

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=1024,
    ).to(device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            min_new_tokens=min_new_tokens,
            num_beams=6,
            repetition_penalty=2.0,
            length_penalty=1.2,
            early_stopping=True,
        )

    summary = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()

    orig_len    = len(cleaned)
    summary_len = len(summary)
    compression = f"{(summary_len / orig_len * 100):.1f}%" if orig_len > 0 else "0%"

    return {
        "summary":          summary,
        "sentences_used":   0,
        "total_sentences":  len(sentences),
        "compression_rate": compression,
        "method":           "mT5_multilingual_XLSum",
        "keywords":         extract_keywords(cleaned),
    }


# ─── Fonction principale ───────────────────────────────────────

def summarize(
    text: str,
    n_sentences: int = 3,
    doc_type: str = "autre",
    max_chars: Optional[int] = None,
) -> dict:
    """
    Génère un résumé du texte : mT5 en priorité, TextRank en fallback.

    Args:
        text:        texte brut (issu OCR)
        n_sentences: nombre de phrases dans le résumé (défaut 3, ignoré par mT5)
        doc_type:    type de document — pilote la longueur cible et le prompt mT5
        max_chars:   tronquer le résumé à max_chars caractères (coupe à la dernière phrase)

    Returns:
        {
            "summary":           "Résumé généré...",
            "sentences_used":    0,
            "total_sentences":   24,
            "compression_rate":  "12.5%",
            "method":            "mT5_multilingual_XLSum" | "TextRank+TF-IDF",
            "keywords":          ["éducation", "formation", "ENIAD", ...],
            "doc_type":          "facture",
            "max_chars_applied": 500 | None,
        }
    """
    if not text or not text.strip():
        return _empty(doc_type, max_chars)

    try:
        result = _summarize_mt5(text, n_sentences=n_sentences, doc_type=doc_type, max_chars=max_chars)
    except Exception as e:
        print(f"mT5 failed: {e}, falling back to TextRank")
        result = _summarize_textrank(text, n_sentences=n_sentences)

    result["summary"] = _apply_max_chars(result["summary"], max_chars)
    print(f"[summarize] max_chars={max_chars}, summary_len={len(result['summary'])}")
    result["doc_type"] = doc_type
    result["max_chars_applied"] = max_chars
    return result


def _summarize_textrank(text: str, n_sentences: int = 3) -> dict:
    """Résumé extractif TextRank + TF-IDF (ancien moteur, utilisé en fallback)."""
    text = clean_text(text[:20_000])   # limite à 20k chars
    sentences = split_sentences(text)

    if not sentences:
        return _empty()

    # Si le texte est déjà court → retourner tel quel
    if len(sentences) <= n_sentences:
        return {
            "summary":          text,
            "sentences_used":   len(sentences),
            "total_sentences":  len(sentences),
            "compression_rate": "100%",
            "method":           "TextRank+TF-IDF",
            "keywords":         extract_keywords(text),
        }

    # TextRank scores
    scores = textrank(sentences)

    # Score final = TextRank * position_bonus
    final_scores = [
        scores[i] * position_bonus(i, len(sentences))
        for i in range(len(sentences))
    ]

    # Sélectionner les n_sentences meilleures phrases
    ranked_idx = sorted(range(len(sentences)), key=lambda i: final_scores[i], reverse=True)
    selected   = sorted(ranked_idx[:n_sentences])   # remettre dans l'ordre original

    summary = " ".join(sentences[i] for i in selected)

    orig_len    = len(text)
    summary_len = len(summary)
    compression = f"{(summary_len / orig_len * 100):.1f}%" if orig_len > 0 else "0%"

    return {
        "summary":          summary,
        "sentences_used":   len(selected),
        "total_sentences":  len(sentences),
        "compression_rate": compression,
        "method":           "TextRank+TF-IDF",
        "keywords":         extract_keywords(text),
    }


def _empty(doc_type: str = "autre", max_chars: Optional[int] = None) -> dict:
    return {
        "summary":           "",
        "sentences_used":    0,
        "total_sentences":   0,
        "compression_rate":  "0%",
        "method":            "TextRank+TF-IDF",
        "keywords":          [],
        "doc_type":          doc_type,
        "max_chars_applied": max_chars,
    }


# ─── Extraction mots-clés ──────────────────────────────────────

def extract_keywords(text: str, top_k: int = 8) -> list[str]:
    """
    Extrait les mots-clés par TF-IDF sur le document entier.
    Retourne les top_k mots les plus significatifs.
    """
    words = re.findall(r'\b[a-zA-ZÀ-ÿ]{4,}\b', text.lower())
    words = [w for w in words if w not in STOPWORDS_FR]
    if not words:
        return []
    counts = Counter(words)
    total  = len(words)
    # Score simple : fréquence relative
    scored = [(w, cnt / total) for w, cnt in counts.most_common(30)]
    # Bonus pour mots capitalisés dans le texte original (noms propres)
    caps   = set(re.findall(r'\b[A-ZÁÀÂÉÈÊËÎÏÔÙÛÜ][a-záàâéèêëîïôùûü]{3,}\b', text))
    caps_lower = {c.lower() for c in caps}
    boosted = [(w, sc * (1.5 if w in caps_lower else 1.0)) for w, sc in scored]
    boosted.sort(key=lambda x: x[1], reverse=True)
    return [w for w, _ in boosted[:top_k]]


# ─── Wrapper FastAPI ──────────────────────────────────────────

def get_summary(
    text: str,
    n_sentences: int = 3,
    doc_type: str = "autre",
    max_chars: Optional[int] = None,
) -> dict:
    """
    Appelé depuis routes/documents.py
    Ne lève jamais d'exception.
    """
    try:
        return summarize(text, n_sentences=n_sentences, doc_type=doc_type, max_chars=max_chars)
    except Exception as e:
        return {**_empty(doc_type, max_chars), "error": str(e)}


# ─── CLI ──────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser(description="Résumé automatique — PFA ENIAD")
    grp = p.add_mutually_exclusive_group(required=True)
    grp.add_argument("--text", type=str,  help="Texte à résumer")
    grp.add_argument("--file", type=str,  help="Fichier texte à résumer")
    p.add_argument("--sentences", type=int, default=3, help="Nombre de phrases (défaut 3)")
    p.add_argument("--keywords",  action="store_true",  help="Afficher les mots-clés")
    args = p.parse_args()

    text = open(args.file, encoding="utf-8").read() if args.file else args.text
    result = summarize(text, n_sentences=args.sentences)

    print(f"\n{'='*60}")
    print(f"  RÉSUMÉ AUTOMATIQUE — {result['method']}")
    print(f"{'='*60}")
    print(f"\n{result['summary']}\n")
    print(f"  Phrases : {result['sentences_used']} / {result['total_sentences']}")
    print(f"  Taux de compression : {result['compression_rate']}")

    if args.keywords or True:
        print(f"\n  Mots-clés : {', '.join(result['keywords'])}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
