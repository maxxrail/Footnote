"""Compute BGE vectors for the eval seed corpus's chunks: analyst/evals/seed_corpus/bge_vectors.npz.

    uv run python scripts/build_seed_vectors.py postgresql+psycopg://analyst:analyst@localhost:5433/analyst_seed

Reads the chunks of a database seeded from the corpus (any embedder), embeds each chunk's
indexed text with the BGE model (ONNX or sentence-transformers, whichever is installed)
and stores them keyed by sha256 of that text. Re-run after the corpus or the chunker
changes; the seed falls back to embedding any chunk it has no vector for.
"""

from __future__ import annotations

import hashlib
import sys

import numpy as np
from sqlalchemy import select

from analyst.db.models import Chunk, indexed_text
from analyst.db.session import get_engine, session_scope
from analyst.evals.seed import VECTORS
from analyst.retrieval.embed import model_embedder


def main(url: str) -> int:
    with session_scope(get_engine(url)) as s:
        texts = [
            indexed_text(c, t)
            for c, t in s.execute(select(Chunk.context, Chunk.text).order_by(Chunk.id))
        ]
    emb = model_embedder()
    # float16 keeps the file under the repo's 1 MB limit; max error 1.2e-4, and the top 10
    # of 10 test queries were identical to float32 (ADR 0008).
    vecs = np.array(emb.embed_documents(texts), dtype=np.float32).astype(np.float16)
    keys = np.array([hashlib.sha256(t.encode("utf-8")).hexdigest() for t in texts])
    np.savez_compressed(VECTORS, model=np.array(emb.name), sha256=keys, vectors=vecs)
    print(f"{len(texts)} vectors ({emb.name}) -> {VECTORS} ({VECTORS.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
