# NexRAG Policy Bot

A minimal, end-to-end harness to **test [NexRAG](https://github.com/kevinrawal/nexrag)**:
a company-policy Q&A chatbot built with *only native NexRAG components* — every
pipeline decision lives in YAML, there is no custom RAG code.
This demo pins NexRAG 1.0.0 and uses its explicit `nexrag.legacy` migration
facade; it demonstrates the legacy YAML pipeline, not the new v1 SDK.

What it exercises:

| Feature | How |
| --- | --- |
| Ingestion pipeline | `ingest.py` → `NexRAG.ingest()` (loader → chunker → embedder → Chroma) |
| Query pipeline | `NexRAG.query()` (embed → retrieve → prompt → LLM) |
| Streaming | `NexRAG.stream_query()` token-by-token in the UI |
| Observability | NexRAG's native OpenTelemetry → Prometheus on `:9464` |
| LLM-as-judge metrics | native `evaluations` (faithfulness, answer relevance, context diversity) |
| Grafana dashboard | auto-provisioned, reads from Prometheus |
| UI | single-file Streamlit app |
| Dockerization | `docker compose up` runs app + Prometheus + Grafana |

**Models are free.** Default profile is **fully local via Ollama** (no API key).
Gemini and Pinecone are drop-in profile swaps — *no code changes*.

---

## 1. Prerequisites

- [Ollama](https://ollama.com) running on your host, with the models pulled:
  ```bash
  ollama pull llama3.2
  ollama pull nomic-embed-text
  ```
- Docker + Docker Compose (for the dashboard path), **or** Python 3.12+ (for local run).

---

## 2. Run with Docker (full stack: UI + Prometheus + Grafana)

```bash
cp .env.example .env          # defaults are fine for the local Ollama profile
docker compose up --build
```

Then open:

| Service | URL |
| --- | --- |
| Chatbot UI | http://localhost:8501 |
| Grafana dashboard | http://localhost:3000 → "NexRAG — Policy Bot" (admin / admin) |
| Prometheus | http://localhost:9090 |
| Raw metrics | http://localhost:9464/metrics |

The app container ingests the docs in `policies/` on startup (idempotent), then
serves the UI. Ask a question, watch the answer stream, expand **Sources**, and
see latency/tokens/judge scores flow into Grafana.

> Ollama runs on the **host**; containers reach it at `host.docker.internal:11434`
> (preconfigured). On Linux this is wired via `extra_hosts: host-gateway`.

---

## 3. Run locally (no Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python ingest.py        # build the Chroma store
streamlit run app.py    # UI on :8501, metrics on :9464
```

---

## 4. Acceptance test

1. `docker compose up --build`
2. Ask: *"How many paid leave days do I get?"* → 20 days of paid annual leave for full-time employees, with the leave policy cited.
3. Expand **Sources** → see ranked chunks + similarity scores.
4. Grafana → panels for latency, tokens, retrieval scores, and **LLM-as-judge scores** populate.
5. `make metrics` (or open `:9464/metrics`) → confirm `nexrag_*` series exist.

For a quick, offline regression check after installing the requirements:

```bash
python -m unittest discover -s tests -v
```

The smoke test uses the published wheel, real ChromaDB, the bundled policies and
Streamlit's test runner. It substitutes deterministic Ollama responses and
disables telemetry for isolation; it does not qualify live models, Pinecone,
Gemini, or the Grafana dashboard.

---

## 5. Switching profiles (no code changes)

### Gemini (free-tier API key)
```bash
echo "GEMINI_API_KEY=your-key" >> .env
NEXRAG_CONFIG=nexrag.gemini.yaml docker compose up --build
# local:  NEXRAG_CONFIG=nexrag.gemini.yaml python ingest.py && NEXRAG_CONFIG=nexrag.gemini.yaml streamlit run app.py
```

### Pinecone (phase 2 — after Chroma testing)
Create an index with **dimension 768, metric cosine** (matches `nomic-embed-text`),
or let the adapter create it.
```bash
echo "PINECONE_API_KEY=your-key" >> .env
NEXRAG_CONFIG=nexrag.pinecone.yaml docker compose up --build
```

> Switching the **embedder** (e.g. Ollama → Gemini) changes the vectors, so always
> re-run ingestion after such a switch. The Gemini profile uses a separate Chroma
> collection to keep the two from colliding.

---

## 6. Testing against your own NexRAG checkout

`requirements.txt` pins the published NexRAG 1.0.0 release. To test local changes,
install the other requirements and then explicitly install your checkout:
```bash
pip install -r requirements.txt
pip install -e "/path/to/your/nexrag[ollama,gemini,observability,pdf]"
```

---

## Project layout

```
nexrag.yaml            # DEFAULT: local Ollama + Chroma + judges
nexrag.gemini.yaml     # Gemini LLM/embedder/judges
nexrag.pinecone.yaml   # Ollama models + Pinecone store
ingest.py              # reads policies/*.md|*.txt → NexRAG.ingest()
app.py                 # Streamlit chat UI (streaming + sources + metrics)
policies/              # sample company policy docs
Dockerfile, entrypoint.sh, docker-compose.yml
docker/prometheus.yml
docker/grafana/...     # auto-provisioned datasource + dashboard
```

## Notes / gotchas

- **Metric names:** the OpenTelemetry→Prometheus exporter sanitizes names and
  appends units (e.g. `nexrag.stage.duration` → `nexrag_stage_duration_milliseconds_bucket`,
  counters get `_total`). The Grafana panels use regex `__name__` matchers so they
  work regardless of the exact suffix; the bottom table lists every real series so
  you can fine-tune queries.
- **Metrics at boot:** the `:9464` server starts on the first pipeline event. Streamlit
  runs its script lazily (only when a browser connects), so `serve.py` builds the pipeline
  and fires one warmup query *before* launching Streamlit in-process — the exporter is live
  immediately and the UI shares the same pipeline/exporter (`WARMUP=0` to skip the warmup).
- **Judge cost:** `evaluations.sample_rate: 1.0` runs the judges on *every* query so
  you can see scores while testing. On CPU-only Ollama this adds latency — drop it to
  `0.2` in the YAML once you've seen it working.

## Demo

<img width="1559" height="1600" alt="image" src="https://github.com/user-attachments/assets/0d248244-6f14-4ba6-aee2-79936c93c7a5" />

<img width="1280" height="769" alt="image" src="https://github.com/user-attachments/assets/7514d995-b4a5-4982-8f63-2834a4975d15" />
