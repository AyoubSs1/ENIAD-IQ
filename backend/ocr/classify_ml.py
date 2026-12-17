"""
backend/ocr/classify_ml.py — Classification ML supervisée
Modèles : SVM (LinearSVC) + RandomForest sur TF-IDF features

Usage CLI (depuis backend/):
  python ocr/classify_ml.py --train --data "C:/.../classified.jsonl"
  python ocr/classify_ml.py --eval  --data "C:/.../classified.jsonl"
  python ocr/classify_ml.py --predict --text "Note de service N47 ENIAD"
"""

import os, json, argparse, pickle, warnings
warnings.filterwarnings("ignore")

import numpy as np
from pathlib import Path
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, accuracy_score
from sklearn.preprocessing import LabelEncoder

# ── Chemins ───────────────────────────────────────────────────
BASE_DIR  = Path(__file__).resolve().parent.parent   # = backend/
MODEL_DIR = BASE_DIR / "models"
SVM_PATH  = MODEL_DIR / "svm_pipeline.pkl"
RF_PATH   = MODEL_DIR / "rf_pipeline.pkl"
LE_PATH   = MODEL_DIR / "label_encoder.pkl"
DEFAULT_DATA = BASE_DIR / "ocr" / "ocr_output" / "classified.jsonl"

MIN_DOCS_PER_CLASS = 3   # classes avec moins → supprimées


# ─── Dataset ──────────────────────────────────────────────────

def load_dataset(jsonl_path):
    texts, labels = [], []
    with open(jsonl_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                doc = json.loads(line)
            except json.JSONDecodeError:
                continue
            text  = (doc.get("text") or doc.get("extracted_text") or "").strip()
            label = (doc.get("predicted_type") or doc.get("label") or
                     doc.get("doc_type") or "autre").strip()
            if len(text) < 30:
                continue
            texts.append(text[:3000])
            labels.append(label or "autre")

    print(f"Dataset brut : {len(texts)} docs, {len(set(labels))} classes")
    return texts, labels


def filter_rare_classes(texts, labels, min_docs=MIN_DOCS_PER_CLASS):
    """Supprime les classes avec moins de min_docs exemples."""
    counts = Counter(labels)
    rare   = {lbl for lbl, n in counts.items() if n < min_docs}
    if rare:
        print(f"Classes supprimees (< {min_docs} docs) : {rare}")
        pairs  = [(t, l) for t, l in zip(texts, labels) if l not in rare]
        texts, labels = zip(*pairs)
        texts, labels = list(texts), list(labels)
    return texts, labels


# ─── Pipelines ────────────────────────────────────────────────

def build_svm():
    """LinearSVC direct — pas de CalibratedClassifierCV (evite les erreurs cv)."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=50_000,
            sublinear_tf=True,
            min_df=2,
            strip_accents="unicode",
        )),
        ("clf", LinearSVC(max_iter=5000, C=1.0)),
    ])


def build_rf():
    """RandomForest sur TF-IDF unigrammes."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 1),
            max_features=30_000,
            sublinear_tf=True,
            min_df=2,
            strip_accents="unicode",
        )),
        ("clf", RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=2,
            n_jobs=-1,
            random_state=42,
        )),
    ])


# ─── Train ────────────────────────────────────────────────────

def train(data_path=None):
    data_path = data_path or DEFAULT_DATA
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    texts, labels = load_dataset(data_path)
    texts, labels = filter_rare_classes(texts, labels)

    le = LabelEncoder()
    y  = le.fit_transform(labels)

    # stratify seulement si toutes les classes ont >= 2 membres dans le split
    counts_y     = Counter(y)
    can_stratify = all(n >= 2 for n in counts_y.values())

    X_tr, X_te, y_tr, y_te = train_test_split(
        texts, y,
        test_size=0.2,
        random_state=42,
        stratify=y if can_stratify else None,
    )
    print(f"Train {len(X_tr)} | Test {len(X_te)} | Classes : {len(le.classes_)}")

    # ── SVM ─────────────────────────────────────────────────────
    print("\n[1/2] SVM (LinearSVC)...")
    svm = build_svm()
    svm.fit(X_tr, y_tr)
    svm_acc = accuracy_score(y_te, svm.predict(X_te))
    print(f"  Accuracy SVM : {svm_acc*100:.1f}%")

    # ── RandomForest ─────────────────────────────────────────────
    print("[2/2] RandomForest...")
    rf = build_rf()
    rf.fit(X_tr, y_tr)
    rf_acc = accuracy_score(y_te, rf.predict(X_te))
    print(f"  Accuracy RF  : {rf_acc*100:.1f}%")

    # ── Rapport complet (meilleur modèle) ─────────────────────────
    best      = svm if svm_acc >= rf_acc else rf
    best_name = "SVM" if svm_acc >= rf_acc else "RandomForest"
    print(f"\n=== Meilleur modele : {best_name} ===")
    print(classification_report(
        y_te, best.predict(X_te),
        target_names=le.classes_,
        zero_division=0,
    ))

    # ── Sauvegarde ─────────────────────────────────────────────
    with open(SVM_PATH, "wb") as f: pickle.dump(svm, f)
    with open(RF_PATH,  "wb") as f: pickle.dump(rf,  f)
    with open(LE_PATH,  "wb") as f: pickle.dump(le,  f)
    print(f"Modeles sauvegardes dans : {MODEL_DIR}/")
    return svm, rf, le


# ─── Eval cross-validation ────────────────────────────────────

def evaluate(data_path=None):
    data_path = data_path or DEFAULT_DATA
    texts, labels = load_dataset(data_path)
    texts, labels = filter_rare_classes(texts, labels)
    le = LabelEncoder()
    y  = le.fit_transform(labels)
    print("\n=== Cross-validation 5-fold ===")
    for name, pipe in [("SVM", build_svm()), ("RF", build_rf())]:
        scores = cross_val_score(pipe, texts, y, cv=5, scoring="accuracy", n_jobs=-1)
        print(f"{name:5s} : {scores.mean():.4f} +/- {scores.std():.4f}  "
              f"(min {scores.min():.4f}, max {scores.max():.4f})")


# ─── Predict (singletons en mémoire) ─────────────────────────

_svm_cache = _rf_cache = _le_cache = None


def _load_models():
    global _svm_cache, _rf_cache, _le_cache
    if _svm_cache is None:
        if not SVM_PATH.exists():
            raise FileNotFoundError(
                f"Modeles introuvables dans {MODEL_DIR}/\n"
                "Lancez : python ocr/classify_ml.py --train"
            )
        with open(SVM_PATH, "rb") as f: _svm_cache = pickle.load(f)
        with open(RF_PATH,  "rb") as f: _rf_cache  = pickle.load(f)
        with open(LE_PATH,  "rb") as f: _le_cache  = pickle.load(f)
    assert _svm_cache is not None and _rf_cache is not None and _le_cache is not None
    return _svm_cache, _rf_cache, _le_cache


def _softmax(x):
    """Convertit decision_function LinearSVC en pseudo-probas."""
    e = np.exp(x - x.max())
    return e / e.sum()


def predict(text: str) -> dict:
    """
    Predit la categorie d'un texte.
    SVM  → decision_function → softmax (pseudo-probas)
    RF   → predict_proba (vraies probas)
    Final → moyenne des deux

    Returns:
        {
            "predicted_type":   "note_service",
            "confidence":       "high",
            "confidence_score": 0.94,
            "model":            "SVM+RF ensemble",
            "top3": [["note_service", 0.94], ["decision_admin", 0.04], ...]
        }
    """
    svm, rf, le = _load_models()

    text = text[:3000].strip()
    if not text:
        return _fallback()

    # SVM : decision_function → softmax
    svm_scores = svm.decision_function([text])[0]
    svm_p      = _softmax(svm_scores)

    # RF : vraies probas
    rf_p = rf.predict_proba([text])[0]

    # Moyenne pondérée (SVM légèrement favorisé car meilleur en général)
    avg_p    = 0.55 * svm_p + 0.45 * rf_p
    pred_idx = int(np.argmax(avg_p))
    score    = float(avg_p[pred_idx])
    label    = le.classes_[pred_idx]

    confidence = "high" if score >= 0.70 else "medium" if score >= 0.45 else "low"

    top3 = [
        [le.classes_[i], round(float(avg_p[i]), 4)]
        for i in np.argsort(avg_p)[::-1][:3]
    ]

    return {
        "predicted_type":   label,
        "confidence":       confidence,
        "confidence_score": round(score, 4),
        "model":            "SVM+RF ensemble",
        "top3":             top3,
    }


def _fallback():
    return {
        "predicted_type":   "autre",
        "confidence":       "low",
        "confidence_score": 0.0,
        "model":            "fallback",
        "top3":             [],
    }


def get_ml_prediction(text: str) -> dict:
    """Wrapper FastAPI — ne leve jamais d'exception."""
    try:
        return predict(text)
    except FileNotFoundError:
        return _fallback()
    except Exception:
        return _fallback()


# ─── CLI ──────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser(description="Classification ML SVM+RF — PFA ENIAD")
    p.add_argument("--train",   action="store_true", help="Entrainer les modeles")
    p.add_argument("--eval",    action="store_true", help="Cross-validation 5-fold")
    p.add_argument("--predict", action="store_true", help="Predire un texte")
    p.add_argument("--data",    default=str(DEFAULT_DATA), help="Chemin classified.jsonl")
    p.add_argument("--text",    type=str, help="Texte a predire")
    p.add_argument("--file",    type=str, help="Fichier texte a predire")
    args = p.parse_args()

    if args.train:
        train(args.data)

    elif args.eval:
        evaluate(args.data)

    elif args.predict:
        if args.file:
            text = open(args.file, encoding="utf-8").read()
        elif args.text:
            text = args.text
        else:
            p.error("--predict necessite --text ou --file")
        r = predict(text)
        print(f"\n{'='*55}")
        print(f"  Type      : {r['predicted_type']}")
        print(f"  Confiance : {r['confidence']} ({r['confidence_score']*100:.1f}%)")
        print(f"  Modele    : {r['model']}")
        print(f"\n  Top 3 :")
        for label, sc in r["top3"]:
            bar = chr(9608) * int(sc * 30)
            print(f"    {label:30s} {bar} {sc*100:.1f}%")
        print(f"{'='*55}\n")

    else:
        p.print_help()


if __name__ == "__main__":
    main()