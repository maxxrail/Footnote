"""The eval seed loads the committed corpus into an empty DB, offline and idempotently."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from analyst.db.models import Chunk, Company, FilingText
from analyst.edgar.concepts import get_series
from analyst.evals.seed import seed
from analyst.retrieval.citation import Citation, verify
from analyst.retrieval.embed import HashEmbedder
from analyst.retrieval.search import search

SessionFactory = Callable[[], AbstractContextManager[Session]]


def test_seed_loads_corpus_offline_and_is_idempotent(session_factory: SessionFactory) -> None:
    first = seed(session_factory, HashEmbedder())
    assert first.filings_stored == 8 and first.chunks > 500 and first.embedded == first.chunks
    with session_factory() as s:
        tickers = sorted(s.scalars(select(Company.ticker)))
        assert tickers == ["AAPL", "JPM", "MSFT", "NVDA"]
        assert s.scalar(select(func.count()).select_from(FilingText)) == 8
        aapl = s.scalar(select(Company).where(Company.ticker == "AAPL"))
        assert aapl is not None
        rev = {p.fiscal_year: p.value for p in get_series(s, aapl.cik, "revenue", "FY")}
        assert rev[2025] == 416_161_000_000  # matches the full corpus
        hits: list[Citation] = search(
            "iPhone net sales", ticker="AAPL", k=3, session=s, embedder=HashEmbedder()
        )
        assert hits and all(verify(h, s) for h in hits)
    again = seed(session_factory, HashEmbedder())
    assert (again.facts, again.filings, again.filings_stored, again.chunks, again.embedded) == (
        0,
        0,
        0,
        0,
        0,
    )
    with session_factory() as s:
        assert s.scalar(select(func.count()).select_from(Chunk)) == first.chunks


def test_committed_bge_vectors_cover_every_seed_chunk(session_factory: SessionFactory) -> None:
    import hashlib

    import numpy as np

    from analyst.db.models import indexed_text
    from analyst.evals.seed import VECTORS

    seed(session_factory, HashEmbedder())
    with session_factory() as s:
        texts = [indexed_text(c, t) for c, t in s.execute(select(Chunk.context, Chunk.text))]
    with np.load(VECTORS) as z:
        keys = set(z["sha256"].tolist())
        assert str(z["model"]) == "BAAI/bge-small-en-v1.5"
        assert z["vectors"].shape == (len(keys), 384)
    missing = [t[:60] for t in texts if hashlib.sha256(t.encode()).hexdigest() not in keys]
    assert not missing, f"re-run scripts/build_seed_vectors.py: {len(missing)} chunks lack vectors"


def test_precomputed_embedder_uses_stored_vectors_and_falls_back() -> None:
    import hashlib

    from analyst.retrieval.embed import PrecomputedEmbedder

    inner = HashEmbedder()
    known = hashlib.sha256(b"known text").hexdigest()
    pe = PrecomputedEmbedder(inner, {known: [1.0] + [0.0] * 383})
    a, b = pe.embed_documents(["known text", "other text"])
    assert a[0] == 1.0 and b == inner.embed_query("other text")
    assert pe.hits == 1 and pe.name == inner.name
    assert pe.embed_query("known text") == inner.embed_query("known text")  # queries: the model


def test_onnx_embedder_pools_the_cls_token_and_normalises() -> None:
    from types import SimpleNamespace

    import numpy as np

    from analyst.retrieval.embed import BGE_QUERY_PREFIX, OnnxEmbedder

    seen: list[list[str]] = []
    feeds: list[dict] = []

    class Tok:
        def encode_batch(self, texts: list[str]) -> list[SimpleNamespace]:
            seen.append(texts)
            return [
                SimpleNamespace(ids=[1, 2], attention_mask=[1, 1], type_ids=[0, 0]) for _ in texts
            ]

    class Session:
        def get_inputs(self) -> list[SimpleNamespace]:
            # this export takes no token_type_ids: the embedder must not send them
            return [SimpleNamespace(name="input_ids"), SimpleNamespace(name="attention_mask")]

        def run(self, _: object, feed: dict) -> list[np.ndarray]:
            feeds.append(feed)
            n = feed["input_ids"].shape[0]
            hidden = np.zeros((n, 2, 384), dtype=np.float32)
            hidden[:, 0, 0], hidden[:, 0, 1] = 3.0, 4.0  # CLS token: norm 5
            hidden[:, 1, 2] = 100.0  # a later token, which CLS pooling ignores
            return [hidden]

    e = OnnxEmbedder(batch_size=2)
    e._session, e._tokenizer = Session(), Tok()
    vecs = e.embed_documents(["a", "b", "c"])
    assert len(vecs) == 3 and [len(b) for b in seen] == [2, 1]  # batched
    assert vecs[0][:3] == pytest.approx([0.6, 0.8, 0.0])  # CLS, L2-normalised
    assert all(set(f) == {"input_ids", "attention_mask"} for f in feeds)
    e.embed_query("q")
    assert seen[-1] == [BGE_QUERY_PREFIX + "q"]  # BGE's query instruction
