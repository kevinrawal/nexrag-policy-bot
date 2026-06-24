"""
Launcher: warm up NexRAG (starting the :9464 Prometheus exporter) BEFORE serving,
then run the Streamlit app in-process so the UI shares the same pipeline + exporter.

This replaces `streamlit run app.py` so metrics are live at container boot instead
of only after the first browser session.
"""

from __future__ import annotations

from streamlit import config as st_config
from streamlit.web import bootstrap

import policy_pipeline


def main() -> None:
    st_config.set_option("server.address", "0.0.0.0")
    st_config.set_option("server.port", 8501)
    st_config.set_option("server.headless", True)
    st_config.set_option("browser.gatherUsageStats", False)

    # Build the pipeline + warmup query now → :9464 is serving before Streamlit starts.
    policy_pipeline.get_pipeline()

    # Runs app.py in a ScriptRunner thread of THIS process (shared module globals).
    bootstrap.run("app.py", False, [], {})


if __name__ == "__main__":
    main()
