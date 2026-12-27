"""
Streamlit chat UI for the company-policy RAG bot — native NexRAG, thin wrapper.

- Streaming answers via pipeline.stream_query() (yields tokens, then a final RunMetrics).
- Shows retrieved sources (with scores) and the run metrics for each answer.
- The NexRAG OpenTelemetry observer exposes Prometheus metrics on :9464 (started
  the first time the pipeline emits an event — see the warmup below), which
  Prometheus scrapes and Grafana visualizes.

Run:  streamlit run app.py
Pick profile:  NEXRAG_CONFIG=nexrag.gemini.yaml streamlit run app.py
"""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

from nexrag.legacy import RunMetrics

from policy_pipeline import get_pipeline

load_dotenv()

CONFIG = os.getenv("NEXRAG_CONFIG", "nexrag.yaml")

st.set_page_config(page_title="Company Policy Bot", page_icon="📘", layout="centered")

# Same process as serve.py → returns the already-built, already-warmed pipeline
# whose Prometheus exporter is already serving on :9464.
pipeline = get_pipeline()

st.title("📘 Company Policy Bot")
st.caption(f"NexRAG · config `{CONFIG}` · metrics on :9464 → Prometheus → Grafana")

if "messages" not in st.session_state:
    st.session_state.messages = []

# Replay history.
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask about a company policy…"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        captured: dict[str, object] = {}

        def token_stream():
            """Yield answer tokens; stash the final RunMetrics for later display."""
            for item in pipeline.stream_query(prompt):
                if isinstance(item, RunMetrics):
                    captured["metrics"] = item
                else:
                    yield item

        answer = st.write_stream(token_stream())
        st.session_state.messages.append({"role": "assistant", "content": answer})

        # Run a blocking query for the structured sources (stream yields only text).
        result = pipeline.query(prompt)
        if result.sources:
            with st.expander(f"📎 Sources ({len(result.sources)})"):
                for s in result.sources:
                    st.markdown(
                        f"**[{s.rank}] {s.source or 'unknown'}** — score `{s.score:.3f}`"
                    )
                    st.caption(s.content[:400] + ("…" if len(s.content) > 400 else ""))

        metrics = captured.get("metrics")
        if isinstance(metrics, RunMetrics):
            cols = st.columns(3)
            cols[0].metric("Latency", f"{metrics.total_latency_ms:.0f} ms")
            cols[1].metric("Chunks", metrics.chunks_retrieved or 0)
            tokens = metrics.token_usage.total_tokens if metrics.token_usage else "—"
            cols[2].metric("Tokens", tokens)
            st.caption(
                "LLM-as-judge scores (faithfulness / relevance / context diversity) "
                "are computed off-path and appear in Grafana under `eval.metric_value`."
            )

with st.sidebar:
    st.subheader("Try asking")
    st.markdown(
        "- How many paid leave days do I get?\n"
        "- What's the remote-work policy?\n"
        "- Can I accept a gift from a vendor?\n"
        "- How do I report a security incident?\n"
        "- What is the password policy?"
    )
    st.divider()
    st.caption("Grafana → http://localhost:3000 (admin / admin)")
    st.caption("Raw metrics → http://localhost:9464/metrics")
