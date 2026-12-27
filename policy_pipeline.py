"""
Process-wide NexRAG singleton shared by serve.py (eager boot warmup) and app.py
(the Streamlit script). Streamlit runs the script in a thread of the SAME process,
so both import this module and get the exact same pipeline instance — which means
the OpenTelemetry Prometheus exporter started at boot also captures every UI query.
"""

from __future__ import annotations

import os

from nexrag.legacy import NexRAG

_pipeline: NexRAG | None = None


def get_pipeline() -> NexRAG:
    global _pipeline
    if _pipeline is None:
        _pipeline = NexRAG.from_config(os.getenv("NEXRAG_CONFIG", "nexrag.yaml"))
        # The Prometheus server on :9464 starts on the first emitted event. Fire one
        # tiny query so /metrics is live immediately (WARMUP=0 to skip).
        if os.getenv("WARMUP", "1") == "1":
            try:
                _pipeline.query("warmup")
            except Exception:
                pass
    return _pipeline
