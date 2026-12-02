"""What the API needs, bundled so tests can swap any piece (fake LLM, test DB, temp dirs).

`build_services(settings)` wires the real ones. The LLM is chosen per question:
- `LLM_MODE=anthropic` (default): the real model. Needs `ANTHROPIC_API_KEY`.
- `LLM_MODE=replay`: the recorded smoke-eval answers (`evals/recordings/smoke.json`),
  keyed by question text. Only those questions can be asked; no key is needed. It is for
  CI's browser test: the recording only lines up with the corpus it was made on (the
  4-company seed with the hash embedder), so the server refuses to start on any other.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from analyst.config import Settings
from analyst.db.models import Chunk
from analyst.db.session import session_scope
from analyst.llm.client import LLMClient
from analyst.metrics.prices import CsvPriceProvider, PriceProvider
from analyst.retrieval.embed import Embedder, embedder_for

SessionFactory = Callable[[], AbstractContextManager[Session]]

# Shown in the UI as starting points when the real model is on.
EXAMPLES = [
    "How did NVIDIA's operating margin trend over the last three fiscal years, and what did "
    "management attribute the change to?",
    "What was Microsoft's revenue growth in its latest fiscal year, and what does the MD&A "
    "say drove it?",
    "What does JPMorgan's latest 10-K say about interest rate risk?",
    "What is Apple's EV/Revenue multiple?",
    "What was Tesla's revenue in fiscal 2025?",
]


class LLMUnavailable(Exception):
    """The model can't be called for this request (no key, or not a recorded question)."""


def _norm(question: str) -> str:
    return " ".join(question.split()).casefold()


class ReplayBook:
    """Recorded answers by question: `llm_for(q)` replays the model calls made for q."""

    def __init__(self, recording: Path, dataset: Path) -> None:
        from analyst.evals.replay import Recording

        self.recording = Recording.load(recording)
        self.ids: dict[str, str] = {}
        self.questions: list[str] = []
        for line in dataset.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if item["id"] in self.recording.items:
                self.ids[_norm(item["question"])] = item["id"]
                self.questions.append(item["question"])

    def llm_for(self, question: str) -> LLMClient:
        from analyst.evals.replay import ReplayLLM

        item_id = self.ids.get(_norm(question))
        if item_id is None:
            raise LLMUnavailable(
                "This demo runs on recorded answers (LLM_MODE=replay), so it can only answer "
                "the example questions."
            )
        return ReplayLLM(self.recording, item_id)


@dataclass
class Services:
    settings: Settings
    session_factory: SessionFactory
    prices: PriceProvider
    universe_path: Path
    llm_for: Callable[[str], LLMClient]  # raises LLMUnavailable
    examples: list[str]
    embedder: Callable[[], Embedder]
    workflow_llm: Callable[[], LLMClient]  # raises LLMUnavailable
    executor: ThreadPoolExecutor = field(
        default_factory=lambda: ThreadPoolExecutor(max_workers=4, thread_name_prefix="work")
    )

    @property
    def real_model(self) -> bool:
        """True when model calls cost money (the daily spend cap applies)."""
        return self.settings.llm_mode == "anthropic"


def corpus_embedder(session_factory: SessionFactory) -> Callable[[], Embedder]:
    """The embedder the stored chunks were made with, looked up once on first use."""
    lock = threading.Lock()
    cache: list[Embedder] = []

    def get() -> Embedder:
        with lock:
            if not cache:
                with session_factory() as s:
                    name = s.scalar(
                        select(Chunk.embed_model).where(Chunk.embed_model.is_not(None)).limit(1)
                    )
                cache.append(embedder_for(name))
            return cache[0]

    return get


def check_replay_corpus(session_factory: SessionFactory) -> None:
    """Replayed answers cite refs by number; on another corpus the tools hand out different
    refs, so a recorded `[^n]` could point at a passage that doesn't support the sentence."""
    from analyst.db.models import Company
    from analyst.evals.seed import TICKERS
    from analyst.retrieval.embed import HashEmbedder

    with session_factory() as s:
        tickers = set(s.scalars(select(Company.ticker)))
        models = set(s.scalars(select(Chunk.embed_model).distinct()))
    if tickers != set(TICKERS) or models != {HashEmbedder.name}:
        raise SystemExit(
            "LLM_MODE=replay needs the corpus the recording was made on: the seed tickers "
            f"{sorted(TICKERS)} embedded with the hash embedder "
            "(`python -m analyst.evals.seed --embedder hash` on an empty database). "
            f"This database has {len(tickers)} companies; chunks from "
            f"{sorted(map(str, models))}."
        )


def build_services(settings: Settings) -> Services:  # pragma: no cover - wiring
    from analyst.evals.datasets import DATASETS
    from analyst.llm.client import PRICES

    prices = CsvPriceProvider(settings.prices_path or settings.prices_csv)
    if settings.llm_mode == "replay":
        check_replay_corpus(session_scope)
        book = ReplayBook(settings.replay_path, DATASETS / "smoke.jsonl")
        llm_for: Callable[[str], LLMClient] = book.llm_for
        examples = book.questions

        def workflow_llm() -> LLMClient:
            raise LLMUnavailable("Workflows that call the model need LLM_MODE=anthropic.")

    elif settings.llm_mode == "anthropic":
        if settings.anthropic_model not in PRICES:
            # the spend cap counts dollars; a model with no price would count as free
            raise SystemExit(
                f"ANTHROPIC_MODEL={settings.anthropic_model!r} has no price in "
                "analyst/llm/client.py PRICES; add it so the daily spend cap can count it."
            )
        examples = EXAMPLES

        def workflow_llm() -> LLMClient:
            if settings.anthropic_api_key is None:
                raise LLMUnavailable("ANTHROPIC_API_KEY is not set on the server.")
            from analyst.llm.client import AnthropicLLM

            return AnthropicLLM()

        def llm_for(question: str) -> LLMClient:
            return workflow_llm()

    else:
        raise SystemExit(f"LLM_MODE must be anthropic or replay, not {settings.llm_mode!r}")

    return Services(
        settings=settings,
        session_factory=session_scope,
        prices=prices,
        universe_path=settings.universe_csv,
        llm_for=llm_for,
        examples=examples,
        embedder=corpus_embedder(session_scope),
        workflow_llm=workflow_llm,
    )
