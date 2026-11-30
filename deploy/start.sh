#!/usr/bin/env bash
# Starts the FastAPI backend (internal) and the Streamlit UI (public port).
set -e

# Backend on localhost only; the UI talks to it
uvicorn app.api.main:app --host 127.0.0.1 --port 8000 &

# Wait until the backend answers before opening the UI
for i in $(seq 1 30); do
  if python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" 2>/dev/null; then
    break
  fi
  sleep 1
done

exec streamlit run frontend/app.py \
  --server.port "${PORT:-7860}" \
  --server.address 0.0.0.0 \
  --server.headless true \
  --browser.gatherUsageStats false
