#!/usr/bin/env bash
set -e
[ -f .env ] || cp .env.example .env
( cd backend && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && python -m app.scripts_seed )
echo "Backend ready. Run: cd backend && source .venv/bin/activate && uvicorn app.main:app --reload --port 8000"
echo "Worker: cd backend && source .venv/bin/activate && python -m app.worker"
echo "Frontend: cd frontend && npm install && npm run dev"
