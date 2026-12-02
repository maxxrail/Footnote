"""Embeddings behind a small protocol, so tests use a fake and the model is swappable.

Default: local `BAAI/bge-small-en-v1.5` (384 dims, free, CPU is fine), run one of two ways:
- sentence-transformers + torch (`uv sync --extra ml`), used for indexing;
- the model's own ONNX export with onnxruntime (`--extra serve`), used by the API and the
  Docker image, which then needs no torch (ADR 0008: same vectors, max |diff| < 1e-5).
`default_embedder()` picks whichever is installed (sentence-transformers first). Both carry
the model name, so chunks embedded by one are searched by the other. Vectors are
L2-normalised, so cosine distance is what pgvector's `vector_cosine_ops` index measures.
"""

from __future__ import annotations

import hashlib
import importlib.util
import math
import re
import threading
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from analyst.db.models import EMBEDDING_DIM, Chunk, indexed_text

DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"
# The Hugging Face revision whose onnx/model.onnx the ONNX embedder runs (pinned, so the
# Docker image and local runs load the same weights).
DEFAULT_REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
MAX_TOKENS = 512
# BGE v1.5 recommends this instruction on short queries (not on passages).
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class Embedder(Protocol):
    name: str
    dim: int

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class SentenceTransformerEmbedder:
    """Local sentence-transformers model. Loaded lazily (the import pulls in torch)."""

    def __init__(self, model_name: str = DEFAULT_MODEL, batch_size: int = 32) -> None:
        self.name = model_name
        self.batch_size = batch_size
        self._model: Any = None
        self.dim = EMBEDDING_DIM

    @property
    def model(self) -> Any:
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:  # pragma: no cover - depends on the install
                raise SystemExit(
                    "sentence-transformers is not installed: run `uv sync --extra dev --extra ml`"
                ) from exc
            self._model = SentenceTransformer(self.name, device="cpu")
            self.dim = int(self._model.get_sentence_embedding_dimension())
        return self._model

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        vecs = self.model.encode(list(texts), batch_size=self.batch_size, normalize_embeddings=True)
        return [v.tolist() for v in vecs]

    def embed_query(self, text: str) -> list[float]:
        prefix = BGE_QUERY_PREFIX if "bge" in self.name.lower() else ""
        return self.model.encode([prefix + text], normalize_embeddings=True)[0].tolist()


class OnnxEmbedder:
    """BGE through onnxruntime: CLS pooling + L2 norm, as sentence-transformers does for it.

    Loads `onnx/model.onnx` and `tokenizer.json` from the Hugging Face cache (downloaded on
    first use; the Docker image downloads them at build time).
    """

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        revision: str = DEFAULT_REVISION,
        batch_size: int = 16,
    ) -> None:
        self.name = model_name
        self.revision = revision
        self.batch_size = batch_size
        self.dim = EMBEDDING_DIM
        self._session: Any = None
        self._tokenizer: Any = None
        self._lock = threading.Lock()  # one onnxruntime session, shared by API threads

    def _load(self) -> None:
        try:
            import onnxruntime
            from huggingface_hub import hf_hub_download
            from tokenizers import Tokenizer
        except ImportError as exc:  # pragma: no cover - depends on the install
            raise SystemExit("onnxruntime is not installed: run `uv sync --extra serve`") from exc
        model = hf_hub_download(self.name, "onnx/model.onnx", revision=self.revision)
        tok = hf_hub_download(self.name, "tokenizer.json", revision=self.revision)
        self._tokenizer = Tokenizer.from_file(tok)
        self._tokenizer.enable_truncation(MAX_TOKENS)
        self._tokenizer.enable_padding()
        opts = onnxruntime.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.enable_cpu_mem_arena = False  # the arena keeps its peak; a 512 MB host can't spare it
        self._session = onnxruntime.InferenceSession(
            model, opts, providers=["CPUExecutionProvider"]
        )

    def _encode(self, texts: Sequence[str]) -> list[list[float]]:
        import numpy as np

        with self._lock:
            if self._session is None:
                self._load()
            out: list[list[float]] = []
            names = {i.name for i in self._session.get_inputs()}
            for i in range(0, len(texts), self.batch_size):
                enc = self._tokenizer.encode_batch(list(texts[i : i + self.batch_size]))
                feed = {
                    "input_ids": np.array([e.ids for e in enc], dtype=np.int64),
                    "attention_mask": np.array([e.attention_mask for e in enc], dtype=np.int64),
                    "token_type_ids": np.array([e.type_ids for e in enc], dtype=np.int64),
                }
                hidden = self._session.run(None, {k: v for k, v in feed.items() if k in names})[0]
                cls = hidden[:, 0, :]
                cls = cls / np.linalg.norm(cls, axis=1, keepdims=True)
                out += [v.astype(float).tolist() for v in cls]
            return out

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return self._encode(texts)

    def embed_query(self, text: str) -> list[float]:
        prefix = BGE_QUERY_PREFIX if "bge" in self.name.lower() else ""
        return self._encode([prefix + text])[0]


class PrecomputedEmbedder:
    """Documents whose vectors were computed before (keyed by sha256 of the text) get the
    stored vector; anything else goes to `inner`. Queries always go to `inner`.

    The eval seed ships BGE vectors for its chunks (`seed_corpus/bge_vectors.npz`), so a
    fresh `docker compose up` doesn't spend minutes embedding on a small CPU.
    """

    def __init__(self, inner: Embedder, vectors: dict[str, list[float]]) -> None:
        self.inner = inner
        self.vectors = vectors
        self.name = inner.name
        self.dim = inner.dim
        self.hits = 0

    @classmethod
    def load(cls, inner: Embedder, path: Path) -> PrecomputedEmbedder:
        import numpy as np

        with np.load(path) as z:
            if str(z["model"]) != inner.name:
                return cls(inner, {})
            vectors = {
                str(h): v.astype(float).tolist()
                for h, v in zip(z["sha256"], z["vectors"], strict=True)
            }
        return cls(inner, vectors)

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        keys = [hashlib.sha256(t.encode("utf-8")).hexdigest() for t in texts]
        missing = [t for t, k in zip(texts, keys, strict=True) if k not in self.vectors]
        fresh = iter(self.inner.embed_documents(missing) if missing else [])
        out = []
        for k in keys:
            if k in self.vectors:
                self.hits += 1
                out.append(self.vectors[k])
            else:
                out.append(next(fresh))
        return out

    def embed_query(self, text: str) -> list[float]:
        return self.inner.embed_query(text)


_WORD = re.compile(r"[a-z0-9]+")


class HashEmbedder:
    """Deterministic bag-of-words embedder for tests: texts sharing words are close."""

    name = "test-hash"

    def __init__(self, dim: int = EMBEDDING_DIM) -> None:
        self.dim = dim

    def _vec(self, text: str) -> list[float]:
        v = [0.0] * self.dim
        for w in _WORD.findall(text.lower()):
            h = int.from_bytes(hashlib.blake2b(w.encode(), digest_size=8).digest(), "big")
            v[h % self.dim] += 1.0
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / n for x in v]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


def installed(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


def model_embedder(model_name: str = DEFAULT_MODEL) -> Embedder:
    """The real model, by whichever runtime is installed (sentence-transformers first)."""
    if installed("sentence_transformers"):
        return SentenceTransformerEmbedder(model_name)
    if installed("onnxruntime"):
        if model_name != DEFAULT_MODEL:
            # the ONNX path pins one model's file and revision
            raise SystemExit(
                f"chunks were embedded with {model_name!r}; the ONNX embedder only runs "
                f"{DEFAULT_MODEL}. Install `--extra ml` or re-embed."
            )
        return OnnxEmbedder(model_name)
    raise SystemExit("no embedding runtime: run `uv sync --extra ml` or `uv sync --extra serve`")


def embedder_for(name: str | None) -> Embedder:
    """The embedder that made chunks stored with `embed_model = name` (queries must match)."""
    if name is None or name == HashEmbedder.name:
        return HashEmbedder()
    return model_embedder(name)


@lru_cache
def default_embedder() -> Embedder:
    return model_embedder()


def embed_pending(
    session: Session,
    embedder: Embedder,
    batch_size: int = 64,
    limit: int | None = None,
    progress: Any = None,
) -> int:
    """Embed chunks that have no embedding (or one from another model). Returns count.

    Commits after each batch, so an interrupted run keeps its progress.
    """
    pending = or_(Chunk.embedding.is_(None), Chunk.embed_model.is_distinct_from(embedder.name))
    ids = list(session.scalars(select(Chunk.id).where(pending).order_by(Chunk.id)))
    if limit is not None:
        ids = ids[:limit]
    done = 0
    for i in range(0, len(ids), batch_size):
        batch = ids[i : i + batch_size]
        # header + text: chunk text says "we", the header names the company and section
        # (columns, not ORM objects: the session would keep every loaded chunk in memory)
        rows = [
            (cid, indexed_text(context, text))
            for cid, context, text in session.execute(
                select(Chunk.id, Chunk.context, Chunk.text)
                .where(Chunk.id.in_(batch))
                .order_by(Chunk.id)
            )
        ]
        vecs = embedder.embed_documents([t for _, t in rows])
        session.execute(
            update(Chunk),
            [
                {"id": cid, "embedding": v, "embed_model": embedder.name}
                for (cid, _), v in zip(rows, vecs, strict=True)
            ],
        )
        session.commit()
        done += len(rows)
        if progress:
            progress(done, len(ids))
    return done
