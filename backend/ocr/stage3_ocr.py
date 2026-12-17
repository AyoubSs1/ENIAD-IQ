"""
STAGE 3 — OCR Pipeline
Processes PDFs AND images (png, jpg, jpeg, tiff).
- PDFs: tries native text first, falls back to Tesseract
- Images: runs Tesseract directly (no native text possible)
- Saves extracted text + metadata to ocr_output/dataset.jsonl
"""

import os, json, argparse, time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import pytesseract
if os.name == "nt":
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ── Config ────────────────────────────────────────────────────────────────────
GENERATED_DIR = Path("generated")
SCRAPED_DIR   = Path("scraped")
OUTPUT_DIR    = Path("ocr_output")
DATASET_FILE  = OUTPUT_DIR / "dataset.jsonl"
LOG_FILE      = Path("logs/ocr_log.json")
MIN_CHARS     = 50

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"}
PDF_EXTENSIONS   = {".pdf"}

# ── Helpers ───────────────────────────────────────────────────────────────────
def get_doc_type_from_path(path: Path) -> str:
    known = ["note_de_service", "rapport", "compte_rendu", "examen",
             "releve_notes", "attestation", "cours", "bulletin_officiel",
             "document_administratif", "document_general", "memoire_pfa"]
    for part in reversed(path.parts[:-1]):
        if part not in ("generated", "scraped", "ocr_output", "uploads", "."):
            for k in known:
                if k in part.lower() or k in path.name.lower():
                    return k
            return part
    return "unknown"

def detect_language(text: str) -> str:
    arabic = sum(1 for c in text if "\u0600" <= c <= "\u06FF")
    tl = text.lower()
    if arabic > 100:
        return "ar"
    if any(w in tl for w in ["le ", "la ", "les ", "est ", "une ", "des "]):
        return "fr"
    if any(w in tl for w in ["the ", "and ", "of ", "is ", "in "]):
        return "en"
    return "unknown"

# ── PDF extraction ─────────────────────────────────────────────────────────────
def extract_native_text(pdf_path: Path) -> str:
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            pages = [p.extract_text() for p in pdf.pages if p.extract_text()]
            return "\n\n".join(p.strip() for p in pages)
    except Exception:
        return ""

def extract_pdf_with_ocr(pdf_path: Path) -> tuple[str, str]:
    try:
        from pdf2image import convert_from_path
        import pytesseract
        pages = convert_from_path(str(pdf_path), dpi=200)
        texts = [pytesseract.image_to_string(p, lang="fra+eng").strip() for p in pages]
        return "\n\n--- page ---\n\n".join(texts), "tesseract_pdf"
    except ImportError:
        return "", "unavailable"
    except Exception as e:
        return "", f"error:{e}"

# ── Image extraction ───────────────────────────────────────────────────────────
def extract_image_with_ocr(img_path: Path) -> tuple[str, str]:
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(img_path)
        text = pytesseract.image_to_string(img, lang="fra+eng").strip()
        return text, "tesseract_image"
    except ImportError:
        return "", "unavailable"
    except Exception as e:
        return "", f"error:{e}"

# ── Main processor — works for PDF and images ──────────────────────────────────
def process_file(file_path: Path) -> dict:
    ext = file_path.suffix.lower()
    result = {
        "file":               str(file_path),
        "filename":           file_path.name,
        "doc_type":           get_doc_type_from_path(file_path),
        "source":             "generated" if "generated" in str(file_path) else
                              "upload"    if "uploads"   in str(file_path) else "scraped",
        "file_format":        ext.lstrip("."),
        "text":               "",
        "char_count":         0,
        "extraction_method":  "",
        "language_detected":  "",
        "status":             "ok",
    }

    if ext in PDF_EXTENSIONS:
        # Try native first
        native = extract_native_text(file_path)
        if len(native) >= MIN_CHARS:
            result["text"] = native
            result["extraction_method"] = "pdfplumber_native"
        else:
            ocr_text, engine = extract_pdf_with_ocr(file_path)
            if len(ocr_text) >= MIN_CHARS:
                result["text"] = ocr_text
                result["extraction_method"] = engine
            else:
                result["status"] = "empty"
                result["extraction_method"] = "failed"

    elif ext in IMAGE_EXTENSIONS:
        # Images always go through Tesseract
        ocr_text, engine = extract_image_with_ocr(file_path)
        if len(ocr_text) >= MIN_CHARS:
            result["text"] = ocr_text
            result["extraction_method"] = engine
        else:
            result["status"] = "empty"
            result["extraction_method"] = "failed"

    else:
        result["status"] = "skipped"
        result["extraction_method"] = "unsupported_format"

    result["char_count"] = len(result["text"])
    result["language_detected"] = detect_language(result["text"])
    return result

# Keep old name as alias so routes/documents.py still works
process_pdf = process_file

# ── Batch runner ───────────────────────────────────────────────────────────────
def collect_paths(source: str) -> list:
    exts = PDF_EXTENSIONS | IMAGE_EXTENSIONS
    paths = []
    if source in ("all", "generated") and GENERATED_DIR.exists():
        paths += [p for p in GENERATED_DIR.rglob("*") if p.suffix.lower() in exts]
    if source in ("all", "scraped") and SCRAPED_DIR.exists():
        paths += [p for p in SCRAPED_DIR.rglob("*") if p.suffix.lower() in exts]
    return sorted(paths)

def run_pipeline(source: str, workers: int, limit: int):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    paths = collect_paths(source)
    if limit:
        paths = paths[:limit]

    total = len(paths)
    print(f"\nOCR Pipeline — {total} files to process (workers={workers})")
    print("=" * 60)

    stats = {"ok": 0, "empty": 0, "error": 0, "skipped": 0}
    type_counts, lang_counts = {}, {}
    start = time.time()

    with open(DATASET_FILE, "w", encoding="utf-8") as out_f:
        if workers == 1:
            for i, path in enumerate(paths, 1):
                rec = process_file(path)
                out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                stats[rec["status"] if rec["status"] in stats else "ok"] += 1
                type_counts[rec["doc_type"]] = type_counts.get(rec["doc_type"], 0) + 1
                lang_counts[rec["language_detected"]] = lang_counts.get(rec["language_detected"], 0) + 1
                if i % 200 == 0 or i == total:
                    elapsed = time.time() - start
                    print(f"  [{i}/{total}] {elapsed:.0f}s — {i/elapsed:.1f} files/sec")
        else:
            with ProcessPoolExecutor(max_workers=workers) as executor:
                futures = {executor.submit(process_file, p): p for p in paths}
                done = 0
                for future in as_completed(futures):
                    try:
                        rec = future.result()
                        out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        stats[rec["status"] if rec["status"] in stats else "ok"] += 1
                        type_counts[rec["doc_type"]] = type_counts.get(rec["doc_type"], 0) + 1
                        lang_counts[rec["language_detected"]] = lang_counts.get(rec["language_detected"], 0) + 1
                    except Exception:
                        stats["error"] += 1
                    done += 1
                    if done % 200 == 0:
                        print(f"  [{done}/{total}] processed")

    elapsed = time.time() - start
    summary = {
        "total_processed": total,
        "stats": stats,
        "by_doc_type": type_counts,
        "by_language": lang_counts,
        "elapsed_seconds": round(elapsed, 1),
        "dataset_file": str(DATASET_FILE),
    }
    LOG_FILE.write_text(json.dumps(summary, ensure_ascii=False, indent=2))

    print(f"\n{'='*60}")
    print(f"DONE in {elapsed:.0f}s  |  OK:{stats['ok']}  Empty:{stats['empty']}  Error:{stats['error']}")
    print(f"\nDataset → {DATASET_FILE}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source",  choices=["all", "generated", "scraped"], default="all")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--limit",   type=int, default=0)
    args = parser.parse_args()
    run_pipeline(args.source, args.workers, args.limit)

if __name__ == "__main__":
    main()