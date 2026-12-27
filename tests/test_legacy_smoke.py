"""Offline compatibility smoke for the published NexRAG 1.0.0 legacy facade.

Real ingestion, retrieval, persistent Chroma and Streamlit rendering; Ollama
responses are deterministic doubles, not a test of model quality.
"""
from __future__ import annotations

import os
import tempfile
import unittest
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

import yaml
from streamlit.testing.v1 import AppTest

import ingest
import policy_pipeline
from nexrag.legacy import NexRAG, RunMetrics


class FakeOllama:
    def __init__(self, *args, **kwargs):
        pass

    def embeddings(self, *, model, prompt):
        text = prompt.lower()
        # Put the relevant annual-leave passage nearest to the demo question.
        relevant = "paid leave days" in text or "20 days of paid annual leave" in text
        return {"embedding": [1.0, 0.0] if relevant else [0.0, 1.0]}

    def chat(self, *, messages, stream=False, **kwargs):
        prompt = "\n".join(message["content"] for message in messages)
        if "20 days of paid annual leave" not in prompt:
            raise AssertionError("The expected policy evidence was not supplied to the model")
        text = "Full-time employees receive 20 days of paid annual leave (Leave & Time-Off Policy)."
        response = {"message": {"content": text}}
        return iter([response]) if stream else response


class LegacySmoke(unittest.TestCase):
    def test_published_legacy_policy_bot(self):
        self.assertEqual(version("nexrag"), "1.0.0")
        self.assertTrue(callable(NexRAG.from_config))
        root = Path(__file__).resolve().parents[1]
        question = "How many paid leave days do I get?"
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            config = yaml.safe_load((root / "nexrag.yaml").read_text())
            # Keep the smoke independent of fixed ports and background judges.
            config["observability"]["enabled"] = False
            path = directory / "smoke.yaml"
            path.write_text(yaml.safe_dump(config))
            env = {
                "NEXRAG_CONFIG": str(path),
                "CHROMA_PATH": str(directory / "chroma"),
                "WARMUP": "0",
            }
            with (
                patch.dict(os.environ, env),
                patch.object(ingest, "CONFIG", str(path)),
                patch.object(ingest, "POLICIES_DIR", root / "policies"),
                patch.object(policy_pipeline, "_pipeline", None),
                patch("ollama.Client", FakeOllama),
            ):
                ingest.main()
                pipeline = policy_pipeline.get_pipeline()
                result = pipeline.query(question)
                self.assertIn("20 days", result.answer)
                self.assertTrue(any(source.source == "leave_policy.md" for source in result.sources))
                streamed = list(pipeline.stream_query(question))
                self.assertIn("20 days", "".join(item for item in streamed if isinstance(item, str)))
                self.assertIsInstance(streamed[-1], RunMetrics)
                app = AppTest.from_file(str(root / "app.py"), default_timeout=20)
                app.run()
                self.assertFalse(app.exception, app.exception)
                app.chat_input[0].set_value(question).run()
                self.assertFalse(app.exception, app.exception)
                markdown = "\n".join(str(item.value) for item in app.markdown)
                self.assertIn("20 days", markdown)
                self.assertIn("leave_policy.md", markdown)


if __name__ == "__main__":
    unittest.main()
