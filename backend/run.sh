#!/bin/bash
# ─────────────────────────────────────────────────────────────
# run.sh — Lance le backend FastAPI + frontend React
# Usage: bash run.sh
# ─────────────────────────────────────────────────────────────

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}"
echo "  ╔══════════════════════════════════════════╗"
echo "  ║   DocIntelligence — ENIAD Berkane 2026   ║"
echo "  ╚══════════════════════════════════════════╝"
echo -e "${NC}"

# ── Backend ───────────────────────────────────────────────────
echo -e "${GREEN}[1/2] Démarrage Backend FastAPI...${NC}"
cd backend || { echo "Dossier 'backend/' introuvable"; exit 1; }
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!
echo -e "      → http://localhost:8000"
echo -e "      → http://localhost:8000/docs  (Swagger UI)"
cd ..

sleep 2

# ── Frontend ──────────────────────────────────────────────────
echo -e "${GREEN}[2/2] Démarrage Frontend React...${NC}"
cd frontend || { echo "Dossier 'frontend/' introuvable"; exit 1; }
npm run dev &
FRONTEND_PID=$!
echo -e "      → http://localhost:5173"
cd ..

echo ""
echo -e "${YELLOW}Les deux serveurs tournent. Ctrl+C pour arrêter.${NC}"
echo ""

# Arrêter les deux à Ctrl+C
trap "echo 'Arrêt...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" INT
wait