#!/usr/bin/env python3
"""Vérifie l'instance PFA par HTTP avec curl et un document de démonstration."""

import argparse
import json
import subprocess
import tempfile
import time
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def demo_pdf():
    lines = (
        "Compte rendu de reunion pedagogique.",
        "La commission ENIAD examine le calendrier des cours a Berkane.",
        "Le groupe prepare les travaux pratiques de conteneurisation.",
    )
    stream = ("BT /F1 12 Tf 30 180 Td 18 TL " +
              " Tj T* ".join(f"({line})" for line in lines) + " Tj ET").encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 680 210] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(output)


class SmokeTests:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.passed = 0
        self.failed = 0

    def request(self, route, expected=200, args=()):
        with tempfile.TemporaryFile() as body:
            process = subprocess.run(
                ["curl", "-sS", "--max-time", "20", "-w", "%{http_code}",
                 "-o", f"/proc/self/fd/{body.fileno()}", *args, self.base_url + route],
                pass_fds=(body.fileno(),), capture_output=True, check=False,
            )
            if process.returncode:
                raise RuntimeError(f"curl {process.returncode} pour {route}")
            if process.stdout.decode() != str(expected):
                raise RuntimeError(f"{route} HTTP {process.stdout.decode()}, attendu {expected}")
            body.seek(0)
            return body.read()

    def json(self, route, expected=200, args=()):
        return json.loads(self.request(route, expected, args))

    def check(self, label, operation):
        try:
            result = operation()
            if result is False:
                raise RuntimeError("contrat de réponse invalide")
        except (RuntimeError, ValueError, KeyError, subprocess.CalledProcessError) as error:
            self.failed += 1
            print(f"ÉCHEC | {label} | {error}", flush=True)
            return None

        self.passed += 1
        print(f"OK | {label}", flush=True)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8081")
    parser.add_argument("--persist", action="store_true",
                        help="Exécute down et up sur le projet Compose courant, puis relit le document.")
    args = parser.parse_args()
    suite = SmokeTests(args.url)
    print(f"Instance vérifiée par curl {args.url}", flush=True)

    suite.check("Page d'accueil HTTP 200 et HTML React",
                lambda: b'id="root"' in suite.request("/"))
    suite.check("Repli SPA sur un chemin profond",
                lambda: b'id="root"' in suite.request("/verification/navigation"))
    suite.check("Healthcheck FastAPI via /api/health",
                lambda: suite.json("/api/health") == {"status": "ok"})
    suite.check("Swagger et schéma OpenAPI derrière /api",
                lambda: b"/api/openapi.json" in suite.request("/api/docs")
                and "/documents/upload" in suite.json("/api/openapi.json")["paths"])
    suite.check("Statistiques des documents lues via SQLite",
                lambda: isinstance(suite.json("/api/documents/stats")["total"], int))
    suite.check("Taxonomie exposée par FastAPI",
                lambda: bool(suite.json("/api/documents/taxonomy")))
    suite.check("Refus d'une connexion délibérément invalide",
                lambda: suite.json("/api/auth/login", 401, (
                    "-H", "Content-Type: application/json", "-d",
                    '{"email":"test@invalid.example","password":"invalide","role":"admin"}',
                )))

    with tempfile.TemporaryDirectory(prefix="pfa-smoke-") as directory:
        fixture = Path(directory) / f"demo-pfa-{uuid.uuid4().hex[:10]}.pdf"
        raw_pdf = demo_pdf()
        fixture.write_bytes(raw_pdf)
        document_id = suite.check("Dépôt du PDF synthétique et réponse 202",
                                  lambda: suite.json("/api/documents/upload", 202,
                                                     ("-F", f"file=@{fixture}"))["document_id"])
        if document_id is not None:
            detail = f"/api/documents/{document_id}"
            stored_file = f"/api/uploads/{fixture.name}"
            print(f"Document de démonstration {document_id} ({fixture.name})", flush=True)

            def processed():
                for _ in range(30):
                    document = suite.json(detail)
                    if document["status"] == "done":
                        return document["filename"] == fixture.name and document["analysis"]["char_count"] > 0
                    if document["status"] == "error":
                        raise RuntimeError("le backend indique une erreur de traitement")
                    time.sleep(2)
                raise RuntimeError("traitement encore en cours après 60 secondes")

            suite.check("Extraction et classification du PDF", processed)
            suite.check("Téléchargement identique au PDF déposé",
                        lambda: suite.request(stored_file) == raw_pdf)

            if args.persist:
                def persist():
                    subprocess.run(["docker", "compose", "down"], cwd=ROOT, check=True)
                    subprocess.run(["docker", "compose", "up", "-d", "--wait", "--wait-timeout", "300"],
                                   cwd=ROOT, check=True)
                    return (suite.json(detail)["filename"] == fixture.name
                            and suite.request(stored_file) == raw_pdf)

                suite.check("Document et fichier conservés après down puis up", persist)
        else:
            print("NON EXÉCUTÉ | Extraction, téléchargement et persistance | dépôt indisponible")

    print(f"BILAN | {suite.passed} réussi(s) | {suite.failed} échoué(s)")
    return bool(suite.failed)


if __name__ == "__main__":
    raise SystemExit(main())
