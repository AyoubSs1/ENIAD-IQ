"""
run_pipeline.py — Master runner
Default: runs Stage 3 (OCR) + Stage 4 (Classification) only.

Usage:
    python run_pipeline.py                  # OCR + Classify (default)
    python run_pipeline.py --test           # quick test: 50 docs
    python run_pipeline.py --lang fr        # classify French docs only
    python run_pipeline.py --eval           # show classification accuracy
    python run_pipeline.py --full           # run all 4 stages including scrape+gen
    python run_pipeline.py --skip-ocr       # classify only (dataset.jsonl already exists)
"""
import argparse, subprocess, sys, time

def run(cmd, desc):
    print(f"\n{'='*60}")
    print(f"▶  {desc}")
    print(f"{'='*60}")
    start = time.time()
    result = subprocess.run([sys.executable] + cmd, cwd=".")
    elapsed = time.time() - start
    if result.returncode != 0:
        print(f"[ERROR] Stage failed (exit {result.returncode})")
    else:
        print(f"[OK] Completed in {elapsed:.0f}s")
    return result.returncode == 0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test",        action="store_true", help="Quick test: 50 docs only")
    parser.add_argument("--full",        action="store_true", help="Run all stages including scrape+gen")
    parser.add_argument("--skip-ocr",    action="store_true", help="Skip stage 3 (use existing dataset.jsonl)")
    parser.add_argument("--lang",        default="fr",        help="Language filter for classifier (default: fr)")
    parser.add_argument("--eval",        action="store_true", help="Evaluate classifier accuracy vs stage3 labels")
    parser.add_argument("--workers",     type=int, default=1, help="Parallel workers for OCR")
    parser.add_argument("--count",       type=int, default=1000)
    args = parser.parse_args()

    print("\n🚀 PFA Document Pipeline — ENIAD Berkane")
    print(f"   Mode: {'TEST' if args.test else 'FULL' if args.full else 'OCR + CLASSIFY'}")

    ok = True

    # ── Stage 1 & 2 — only if --full ──────────────────────────────────────────
    if args.full:
        limit = 5 if args.test else 30
        ok = run(["stage1_scraper.py", "--limit", str(limit)],
                 "Stage 1 — Web Scraping") and ok
        ok = run(["stage2_generator.py", "--count", str(args.count)],
                 "Stage 2 — Synthetic Generation") and ok

    # ── Stage 3 — OCR ─────────────────────────────────────────────────────────
    if not args.skip_ocr:
        limit_arg = ["--limit", "50"] if args.test else []
        ok = run(
            ["stage3_ocr.py", "--source", "all", "--workers", str(args.workers)] + limit_arg,
            "Stage 3 — OCR Extraction"
        ) and ok

    # ── Stage 4 — Classification ───────────────────────────────────────────────
    classify_args = ["stage4_classify.py"]
    if args.lang:
        classify_args += ["--lang", args.lang]
    if args.eval:
        classify_args += ["--eval"]

    ok = run(classify_args, "Stage 4 — Document Classification") and ok

    # ── Summary ────────────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"Pipeline {'✓ COMPLETE' if ok else '⚠ FINISHED WITH ERRORS'}")
    print(f"{'='*60}")
    print("\nOutput structure:")
    print("  scraped/                  ← real PDFs from Moroccan universities")
    print("  generated/                ← synthetic PDFs (7 types)")
    print("  ocr_output/dataset.jsonl  ← extracted text + metadata (stage 3)")
    print("  ocr_output/classified.jsonl ← + predicted_type + confidence (stage 4)")
    print("  logs/ocr_log.json         ← OCR stats")
    print("  logs/classification_report.json ← classification stats")

if __name__ == "__main__":
    main()