"""
STAGE 1 — Web Scraper (v5 — Deep Crawl + Apache Directory + Generate)

Key findings from live verification:
  - ENIAD / UMP faculties: PDFs are linked from individual article pages
    (2 levels deep from homepage). Homepage → article → PDF link.
  - fpn.ump.ma/ftp/ : Real Apache open directory with cours PDFs (confirmed live).
  - HCP: Sequential integer IDs at hcp.ma/file/{id}/
  - SGG/BO: Numbered PDFs at sgg.gov.ma/BO/FR/2873/{year}/BO_{num}_fr.pdf

Strategies:
  deep_crawl  — homepage → article pages → PDF links (2 levels)
  apache_dir  — recursive Apache directory index crawl
  generate    — probe known URL patterns directly

Usage:
    python stage1_scraper.py
    python stage1_scraper.py --site HCP --limit 30
    python stage1_scraper.py --site UMPO --limit 50
    python stage1_scraper.py --site ENIAD --limit 30
"""

import time
import hashlib
import argparse
import requests
import json
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from pathlib import Path
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ── Config ────────────────────────────────────────────────────────────────────
OUTPUT_DIR  = Path("scraped")
LOG_FILE    = Path("logs/scrape_log.json")
DELAY       = 1.5
TIMEOUT     = 20
MAX_SIZE_MB = 15

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# ── Document type classifier ──────────────────────────────────────────────────
TYPE_KEYWORDS = {
    "note_de_service":        ["note de service", "note circulaire", "instruction"],
    "circulaire":             ["circulaire", "منشور"],
    "rapport":                ["rapport", "bilan", "compte rendu", "تقرير"],
    "cours":                  ["cours", "polycopie", "td", "tp", "exercice", "séquence"],
    "examen":                 ["examen", "sujet", "contrôle", "test", "evaluation"],
    "memoire_pfa":            ["mémoire", "pfa", "projet de fin", "stage", "rapport de stage"],
    "bulletin_officiel":      ["bulletin officiel", "bo n°", "dahir", "décret", "BO_7"],
    "document_administratif": ["attestation", "certificat", "convention", "contrat", "formulaire"],
    "facture":                ["facture", "invoice", "bon de commande", "bon de livraison",
                               "devis", "avoir", "reçu", "quittance", "فاتورة"],
}

def classify(filename: str, url: str) -> str:
    text = (filename + " " + url).lower()
    for doc_type, keywords in TYPE_KEYWORDS.items():
        if any(k in text for k in keywords):
            return doc_type
    return "document_general"

def url_to_filename(url: str, doc_type: str, index: int) -> str:
    h = hashlib.md5(url.encode()).hexdigest()[:8]
    return f"{doc_type}_{index:04d}_{h}.pdf"

# ── HTTP helpers ──────────────────────────────────────────────────────────────
def safe_get(session, url, silent_404=False):
    for verify in (True, False):
        try:
            r = session.get(url, headers=HEADERS, timeout=TIMEOUT,
                            allow_redirects=True, verify=verify)
            r.raise_for_status()
            return r
        except requests.exceptions.SSLError:
            continue
        except requests.exceptions.HTTPError as e:
            if silent_404 and ("404" in str(e) or "Not Found" in str(e)):
                return None
            if not silent_404:
                print(f"  [!] {url[:80]} → {e}")
            return None
        except Exception as e:
            if not silent_404:
                print(f"  [!] {url[:80]} → {e}")
            return None
    return None

def extract_pdf_links(html: str, base_url: str) -> list:
    """Return all absolute .pdf links from an HTML string."""
    soup = BeautifulSoup(html, "html.parser")
    seen, links = set(), []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        full = urljoin(base_url, href)
        clean = full.lower().split("?")[0]
        if clean.endswith(".pdf") and full not in seen:
            seen.add(full)
            links.append(full)
    return links

def extract_page_links(html: str, base_url: str, same_domain_only=True) -> list:
    """Return all internal non-PDF links from HTML (for crawling article pages)."""
    soup = BeautifulSoup(html, "html.parser")
    base_domain = urlparse(base_url).netloc
    seen, links = set(), []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith("#") or href.startswith("mailto:"):
            continue
        full = urljoin(base_url, href)
        parsed = urlparse(full)
        if same_domain_only and parsed.netloc != base_domain:
            continue
        clean = full.lower().split("?")[0]
        if not clean.endswith(".pdf") and full not in seen:
            seen.add(full)
            links.append(full)
    return links

def download_pdf(session, url: str, dest: Path) -> bool:
    r = safe_get(session, url, silent_404=True)
    if not r:
        return False
    ct = r.headers.get("Content-Type", "")
    if "pdf" not in ct.lower() and not url.lower().split("?")[0].endswith(".pdf"):
        return False
    content = r.content
    if len(content) < 500 or len(content) > MAX_SIZE_MB * 1024 * 1024:
        return False
    dest.write_bytes(content)
    return True

def run_downloads(session, pdf_links, site_dir, site_name, limit, log):
    pdf_links = list(dict.fromkeys(pdf_links))
    print(f"  → {len(pdf_links)} unique PDF URLs queued")
    downloaded = 0
    for i, url in enumerate(pdf_links):
        if limit and downloaded >= limit:
            break
        raw_name = url.split("/")[-1].split("?")[0]
        doc_type = classify(raw_name, url)
        filename = url_to_filename(url, doc_type, i)
        dest     = site_dir / filename
        if dest.exists():
            downloaded += 1
            continue
        print(f"  [{downloaded+1:03d}] {doc_type:25s} ← {raw_name[:45]}")
        if download_pdf(session, url, dest):
            downloaded += 1
            log.append({"site": site_name, "url": url,
                        "file": str(dest), "doc_type": doc_type})
        time.sleep(DELAY)
    print(f"  ✓ {downloaded} file(s) saved for {site_name}")
    return downloaded

# ── STRATEGY 1: Deep Crawl (2 levels) ────────────────────────────────────────
def strategy_deep_crawl(session, site_name, seed_urls, limit, log):
    """
    Level 0: fetch seed pages, collect PDF links + article page links.
    Level 1: fetch article pages found at level 0, collect more PDF links.
    This handles UMP/ENIAD sites where PDFs are buried in announcement pages.
    """
    site_dir = OUTPUT_DIR / site_name
    site_dir.mkdir(parents=True, exist_ok=True)

    all_pdf_links  = []
    visited_pages  = set()

    for seed in seed_urls:
        print(f"  L0 seed: {seed}")
        r = safe_get(session, seed)
        if not r:
            continue
        base = seed

        # Collect PDFs directly on the seed page
        pdfs = extract_pdf_links(r.text, base)
        all_pdf_links.extend(pdfs)

        # Collect article/sub-pages to crawl one level deeper
        sub_pages = extract_page_links(r.text, base)
        visited_pages.add(seed)

        print(f"       {len(pdfs)} PDFs | {len(sub_pages)} sub-pages to check")
        time.sleep(DELAY)

        for sub_url in sub_pages[:40]:   # cap to avoid crawling entire site
            if sub_url in visited_pages:
                continue
            visited_pages.add(sub_url)
            r2 = safe_get(session, sub_url, silent_404=True)
            if not r2:
                continue
            new_pdfs = extract_pdf_links(r2.text, sub_url)
            if new_pdfs:
                print(f"  L1  {sub_url[:65]}")
                print(f"       +{len(new_pdfs)} PDFs")
                all_pdf_links.extend(new_pdfs)
            time.sleep(DELAY)

    if not all_pdf_links:
        print(f"  [warn] No PDFs found for {site_name}")
        return 0
    return run_downloads(session, all_pdf_links, site_dir, site_name, limit, log)

# ── STRATEGY 2: Apache Directory Crawl ───────────────────────────────────────
def strategy_apache_dir(session, site_name, root_urls, limit, log):
    """
    Recursively crawl Apache open directory listings.
    Confirmed working: fpn.ump.ma/ftp/  (serves course PDFs openly)
    """
    site_dir = OUTPUT_DIR / site_name
    site_dir.mkdir(parents=True, exist_ok=True)

    all_pdf_links = []
    visited = set()

    def crawl_dir(url, depth=0):
        if depth > 5 or url in visited:
            return
        visited.add(url)
        r = safe_get(session, url, silent_404=True)
        if not r:
            return
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href in ("../", "/", "?", "") or href.startswith("?"):
                continue
            full = urljoin(url, href)
            if full.lower().split("?")[0].endswith(".pdf"):
                if full not in all_pdf_links:
                    all_pdf_links.append(full)
            elif href.endswith("/") and full.startswith(url):
                # subdirectory — recurse
                time.sleep(DELAY)
                crawl_dir(full, depth + 1)

    for root in root_urls:
        print(f"  Apache dir: {root}")
        crawl_dir(root)
        print(f"  Found {len(all_pdf_links)} PDFs so far")
        time.sleep(DELAY)

    if not all_pdf_links:
        print(f"  [warn] No PDFs found in Apache dirs for {site_name}")
        return 0
    return run_downloads(session, all_pdf_links, site_dir, site_name, limit, log)

# ── STRATEGY 3: Generate (probe known URL patterns) ───────────────────────────
def strategy_generate(session, site_name, url_list, limit, log):
    site_dir = OUTPUT_DIR / site_name
    site_dir.mkdir(parents=True, exist_ok=True)
    print(f"  Probing {len(url_list)} candidate URLs (404s silently skipped)...")
    return run_downloads(session, url_list, site_dir, site_name, limit, log)

# ── STRATEGY 4: FSR Special (bypass requests URL-mangling bug) ────────────────
def strategy_fsr(session, limit, log):
    """
    requests mis-parses http://www.fsr.ac.ma/DOC/... treating '.ma/DOC' as
    hostname suffix → host becomes 'www.fsr.ac.madoc'.
    Fix: manually set prepped.url after prepare_request() to preserve the
    original URL string before requests' internal urlparse touches it.
    """
    site_name = "FSR_UM5"
    site_dir  = OUTPUT_DIR / site_name
    site_dir.mkdir(parents=True, exist_ok=True)

    seeds = [
        "http://www.fsr.ac.ma/DOC/cours/",
        "http://www.fsr.ac.ma/DOC/cours/informatique/",
        "http://www.fsr.ac.ma/DOC/cours/mathematiques/",
        "http://www.fsr.ac.ma/DOC/cours/physique/",
        "http://www.fsr.ac.ma/DOC/cours/chimie/",
    ]
    all_pdf_links = []

    for seed in seeds:
        print(f"  FSR seed: {seed}")
        req    = requests.Request("GET", seed, headers=HEADERS)
        prepped = session.prepare_request(req)
        prepped.url = seed          # <-- override re-parsed URL with original
        try:
            r = session.send(prepped, timeout=TIMEOUT, verify=False,
                             allow_redirects=True)
            r.raise_for_status()
            pdfs = extract_pdf_links(r.text, seed)
            print(f"       {len(pdfs)} PDFs")
            all_pdf_links.extend(pdfs)
        except Exception as e:
            print(f"  [!] FSR {seed} → {e}")
        time.sleep(DELAY)

    if not all_pdf_links:
        print("  [warn] FSR: no PDFs (server may be offline)")
        return 0
    return run_downloads(session, all_pdf_links, site_dir, site_name, limit, log)

# ── URL generators ────────────────────────────────────────────────────────────
def gen_hcp_urls():
    # Confirmed IDs: 239462, 240386, 242663, 242665, 245263, 246070, 246236
    urls = [f"https://www.hcp.ma/file/{i}/" for i in range(238000, 247500, 25)]
    urls += [
        "https://www.hcp.ma/region-oriental/docs/AHMesfichiers/"
        "Oriental_Note%20sur%20la%20population%20legale_RGPH%202024_Fr.pdf",
        "https://www.hcp.ma/region-rabat/docs/docs/"
        "Note%20RGPH%202024-%20Region%20RSK_VF-1.pdf",
        "https://www.hcp.ma/reg-chaouia/docs/Publications/Pop_legale.pdf",
    ]
    return urls

def gen_bo_sgg_urls():
    # Confirmed: sgg.gov.ma/BO/FR/2873/{year}/BO_{num}_fr.pdf
    urls = []
    for year in (2023, 2024, 2025):
        for num in range(7230, 7460):
            urls.append(
                f"https://www.sgg.gov.ma/BO/FR/2873/{year}/BO_{num}_fr.pdf"
            )
    for year in (2024, 2025):
        for num in range(7280, 7420):
            urls.append(
                f"https://www.sgg.gov.ma/BO/AR/3111/{year}/BO_{num}_Ar.pdf"
            )
    for i in range(1, 30):
        urls.append(
            f"https://www.sgg.gov.ma/Portals/1/PublicationsVJ/"
            f"pvj_2024_2023_{i:02d}.pdf"
        )
    return urls

# ── Site registry ─────────────────────────────────────────────────────────────
SITES = [

    # ── HCP — generate sequential file IDs ───────────────────────────────────
    # {
    #     "name":     "HCP",
    #     "strategy": "generate",
    #     "urls":     gen_hcp_urls(),
    # },

    # # ── Bulletin Officiel SGG — numbered PDFs ─────────────────────────────────
    # {
    #     "name":     "BO_SGG",
    #     "strategy": "generate",
    #     "urls":     gen_bo_sgg_urls(),
    # },

    # ── FSR UM5 Rabat — special URL-fix handler ───────────────────────────────
    {
        "name":     "FSR_UM5",
        "strategy": "fsr_special",
    },

    # ── ENIAD Berkane — deep crawl (PDFs in announcement articles) ────────────
    # Confirmed storage: eniad.ump.ma/storage/files/1/{hex}.pdf
    # These are linked from individual news pages, not from a listing.
    {
        "name":     "ENIAD",
        "strategy": "deep_crawl",
        "seeds":    [
            "https://eniad.ump.ma/fr/actualites",
            "https://eniad.ump.ma/fr/annonces",
            "https://eniad.ump.ma/fr/",
            "https://eniad.ump.ma/",
        ],
    },

    # ── UMPO — two sub-strategies ─────────────────────────────────────────────
    # A) fpn.ump.ma/ftp/ is a REAL open Apache directory — confirmed by search.
    #    Contains course PDFs browseable at depth.
    # B) Other faculty subdomains (encgo, droit, ensao…) use deep_crawl
    #    because PDFs are linked from announcement/notes pages.
    {
        "name":     "UMPO_FPN_apache",
        "strategy": "apache_dir",
        "roots":    [
            "https://fpn.ump.ma/ftp/etudiants/",
            "https://fpn.ump.ma/ftp/",
        ],
    },
    {
        "name":     "UMPO",
        "strategy": "deep_crawl",
        "seeds":    [
            "http://encgo.ump.ma/fr/notes",
            "http://encgo.ump.ma/fr/actualite",
            "http://encgo.ump.ma/",
            "http://droit.ump.ma/fr/actualite",
            "http://droit.ump.ma/",
            "http://ensao.ump.ma/fr/actualite",
            "http://ensao.ump.ma/",
            "http://fso.ump.ma/fr/actualite",
            "http://fso.ump.ma/",
            "http://fmpo.ump.ma/fr/actualite",
            "http://lettres.ump.ma/fr/actualite",
            "http://lettres.ump.ma/",
        ],
    },

    # ── UM6P — deep crawl research lab subdomains ─────────────────────────────
    # Main um6p.ma is JS-rendered. Confirmed PDF at:
    # mathematicsanddecision.um6p.ma (WordPress), myapi.um6p.ma/sites/default/
    {
        "name":     "UM6P",
        "strategy": "deep_crawl",
        "seeds":    [
            "https://ias.um6p.ma/projects/",
            "https://ias.um6p.ma/",
            "https://sci.um6p.ma/",
            "https://www.um6p.ma/fr/publications",
            "https://www.um6p.ma/en/node/7161",
        ],
    },
]

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=30,
                        help="Max PDFs per site (default: 30)")
    parser.add_argument("--site",  type=str, default=None,
                        help="Run one site: HCP, BO_SGG, ENIAD, UMPO, "
                             "UMPO_FPN_apache, UM6P, FSR_UM5")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    log, total = [], 0

    sites = [s for s in SITES
             if args.site is None or s["name"] == args.site]
    print(f"Running scraper on {len(sites)} site(s)...\n")

    for site in sites:
        name     = site["name"]
        strategy = site["strategy"]
        print(f"\n{'='*60}\nScraping: {name}  [{strategy}]\n{'='*60}")

        if strategy == "generate":
            n = strategy_generate(session, name, site["urls"],
                                  args.limit, log)
        elif strategy == "deep_crawl":
            n = strategy_deep_crawl(session, name, site["seeds"],
                                    args.limit, log)
        elif strategy == "apache_dir":
            n = strategy_apache_dir(session, name, site["roots"],
                                    args.limit, log)
        elif strategy == "fsr_special":
            n = strategy_fsr(session, args.limit, log)
        else:
            n = 0

        total += n

    LOG_FILE.write_text(json.dumps(log, ensure_ascii=False, indent=2))
    print(f"\n{'='*60}")
    print(f"DONE — Total downloaded: {total} PDFs")
    print(f"Log saved to: {LOG_FILE}")

if __name__ == "__main__":
    main()