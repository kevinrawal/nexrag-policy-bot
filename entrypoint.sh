#!/usr/bin/env bash
set -euo pipefail

# 1) Ingest policy docs into the (persistent, volume-backed) vector store.
#    on_conflict=overwrite makes this safe to re-run on every container start.
echo "==> Ingesting policy documents (config: ${NEXRAG_CONFIG:-nexrag.yaml})"
python ingest.py || {
  echo "!! Ingestion failed. Is Ollama running and reachable at ${OLLAMA_BASE_URL:-http://localhost:11434}?"
  echo "   (Pull models on the host: 'ollama pull llama3.2' and 'ollama pull nomic-embed-text')"
  exit 1
}

# 2) Serve via serve.py: it warms up NexRAG (starting the :9464 Prometheus exporter)
#    BEFORE launching Streamlit in-process, so metrics are live at boot and the UI
#    shares the same pipeline + exporter.
echo "==> Starting UI on :8501 (metrics on :9464)"
exec python serve.py
