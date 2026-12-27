"""
Ingestion entrypoint — loads every policy file in ./policies into the vector store.

Native NexRAG only: NexRAG.from_config(...).ingest(...). The configured loader is
'txt', whose RawTextLoader takes a string (or a (text, source) tuple), NOT a path —
so we read each file here and pass (text, filename) so the filename becomes the
retrievable `source` on every chunk.

Run:  python ingest.py
Pick profile:  NEXRAG_CONFIG=nexrag.gemini.yaml python ingest.py
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from nexrag.legacy import NexRAG

load_dotenv()

CONFIG = os.getenv("NEXRAG_CONFIG", "nexrag.yaml")
POLICIES_DIR = Path(os.getenv("POLICIES_DIR", "policies"))
GLOB = ("*.md", "*.txt")


def main() -> None:
    pipeline = NexRAG.from_config(CONFIG)

    files = sorted(p for pattern in GLOB for p in POLICIES_DIR.glob(pattern))
    if not files:
        raise SystemExit(f"No policy files (*.md, *.txt) found in {POLICIES_DIR.resolve()}")

    print(f"Ingesting {len(files)} file(s) from {POLICIES_DIR}/ using {CONFIG}\n")
    total_chunks = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        # (text, source) → source identifier is surfaced on every retrieved chunk.
        result = pipeline.ingest((text, path.name))
        total_chunks += result.chunks_produced
        print(
            f"  {path.name:32s} → {result.documents_loaded} doc, "
            f"{result.chunks_produced} chunks ({result.latency_ms:.0f} ms)"
        )

    print(f"\nDone. {total_chunks} chunks across {len(files)} files "
          f"in collection '{result.collection_used}'.")


if __name__ == "__main__":
    main()
