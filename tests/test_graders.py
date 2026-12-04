"""Graders against the synthetic CHIP corpus: numeric match, citation validity, refusal,
and the judge prompt (with a fake judge). No network, no LLM."""

from __future__ import annotations

import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select

from analyst.agent.ask import describe
from analyst.agent.citations import ComputedCitation, FactCitation
from analyst.agent.loop import Answer, Trace
from analyst.agent.postcheck import extract
from analyst.agent.tools import ToolBox
from analyst.db.models import Filing
from analyst.evals.datasets import ExpectedSection, Item
from analyst.evals.graders import (
    JUDGE_SYSTEM,
    AnthropicJudge,
    JudgeResult,
    _source_text,
    _span_supports,
    build_judge_prompt,
    citation_valid,
    covering_refs,
    has_numbers,
    headline,
    judge_prompt,
    llm_judge,
    numeric_match,
    refusal_correct,
    resolves,
    section_hit,
    sentences,
)
from analyst.evals.human_labels import passages
from analyst.metrics.prices import CsvPriceProvider
from analyst.retrieval import index as index_mod
from analyst.retrieval.citation import Citation, resolve
from analyst.retrieval.embed import HashEmbedder
from tests.fin_corpus import UNIVERSE_CSV, SessionFactory, seed


@pytest.fixture
def box(session_factory: SessionFactory, tmp_path: Path) -> ToolBox:
    raw = tmp_path / "raw"
    seed(session_factory, raw)
    index_mod.run(raw, session_factory, embedder=HashEmbedder())
    (tmp_path / "u.csv").write_text(UNIVERSE_CSV, encoding="utf-8")
    (tmp_path / "p.csv").write_text("ticker,date,close\nCHIP,2026-11-20,50\n", encoding="utf-8")
    return ToolBox(
        session_factory, CsvPriceProvider(tmp_path / "p.csv"), tmp_path / "u.csv", HashEmbedder()
    )


def answer(text: str, citations: list, refused: bool = False) -> Answer:
    return Answer(
        question="q",
        text=text,
        citations=citations,
        confidence="high",
        refused=refused,
        trace=Trace(),
    )


def num_item(expected: str, unit: str) -> Item:
    return Item(id="n", category="numeric", question="q", expected=expected, unit=unit)


def fact(box: ToolBox, metric: str = "revenue", year: int = 2025) -> FactCitation:
    out = json.loads(
        box.run("get_financials", {"ticker": "CHIP", "metrics": [metric], "fiscal_years": [year]})
    )
    c = box.refs[out["results"][0]["values"][0]["ref"]]
    assert isinstance(c, FactCitation)
    return c


def computed_citation(box: ToolBox) -> ComputedCitation:
    out = json.loads(box.run("compute", {"metric": "growth", "tickers": ["CHIP"]}))
    c = box.refs[out["results"][0]["ref"]]
    assert isinstance(c, ComputedCitation)
    return c


# -- numeric_match -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected", "unit", "ok"),
    [
        ("Revenue was $1.50B in FY2025 [^1].", "1500000000", "USD", True),
        ("Revenue was $1.5 billion [^1].", "1523000000", "USD", True),  # written rounding
        ("Revenue was $1.6 billion [^1].", "1500000000", "USD", False),
        (
            "For the year ended December 31, 2025, revenue was $1,500 million.",
            "1500000000",
            "USD",
            True,
        ),
        ("Revenue grew 25.0% from $1.2B to $1.5B.", "0.25", "ratio", True),  # % before $
        ("Revenue went from $1.2B to $1.5B, up 25.0%.", "0.25", "ratio", True),  # $ first
        ("Revenue grew 26%.", "0.25", "ratio", False),
        ("Revenue fell 5.7% a year.", "-0.0571", "ratio", True),
        ("Revenue grew 5.7% a year.", "-0.0571", "ratio", False),  # wrong direction
        ("The CAGR was -5.7%.", "-0.0571", "ratio", True),
        ("Diluted EPS was $3.60.", "3.6", "USD/shares", True),
        ("EV/Revenue is 3.2x.", "3.2333", "x", True),
        ("EV/Revenue is about 3.", "3.2333", "x", True),  # bare number, rounded to the unit
        ("No figure here.", "1", "USD", False),
        # money needs 2+ significant digits for the rounding allowance (review finding)
        ("Diluted EPS was about $6.", "6.42", "USD/shares", False),
        ("Revenue was $52 billion.", "52400000000", "USD", True),
        # a loss written for a positive value (review finding)
        ("It reported a net loss of $2.0 billion.", "2000000000", "USD", False),
        ("Net income was $2.0 billion despite a loss in Q1.", "2000000000", "USD", True),
        # list numbering is not the headline
        ("1. Revenue was $1.50B [^1].", "1500000000", "USD", True),
    ],
)
def test_numeric_match(text: str, expected: str, unit: str, ok: bool) -> None:
    assert numeric_match(answer(text, []), num_item(expected, unit)).passed is ok


def test_numeric_match_within_half_a_percent_even_if_written_precisely() -> None:
    # 0.5% tolerance: $1,503M against 1,500M passes, $1,510M doesn't
    item = num_item("1500000000", "USD")
    assert numeric_match(answer("Revenue was $1,503 million.", []), item).passed
    assert not numeric_match(answer("Revenue was $1,510 million.", []), item).passed


def test_refused_answer_fails_numeric() -> None:
    g = numeric_match(answer("Not in the filings.", [], refused=True), num_item("1", "USD"))
    assert not g.passed and g.detail == "refused"


def test_headline_skips_labels() -> None:
    n = headline("In FY2025 (ended 2025-12-31, per the 10-K Item 7) revenue was $1.5B.", "USD")
    assert n is not None and n.raw == "$1.5B"


# -- citation_valid ----------------------------------------------------------------------------


def test_valid_fact_citation(box: ToolBox, session_factory: SessionFactory) -> None:
    c = fact(box)
    a = answer("Revenue was $1.50B [^1].", [c])
    with session_factory() as s:
        g = citation_valid(s, a, num_item("1500000000", "USD"))
    assert g.passed, g.detail
    assert g.extra["resolved"] == g.extra["total"] == 1


def test_tampered_fact_does_not_resolve(box: ToolBox, session_factory: SessionFactory) -> None:
    c = fact(box).model_copy(update={"value": "1600000000"})
    with session_factory() as s:
        assert not resolves(s, c)
        g = citation_valid(
            s, answer("Revenue was $1.60B [^1].", [c]), num_item("1500000000", "USD")
        )
    assert not g.passed and "don't resolve" in g.detail


def test_headline_cited_to_the_wrong_fact_fails(
    box: ToolBox, session_factory: SessionFactory
) -> None:
    wrong = fact(box, "operating_income")  # 450M, not revenue
    with session_factory() as s:
        g = citation_valid(
            s, answer("Revenue was $1.50B [^1].", [wrong]), num_item("1500000000", "USD")
        )
    assert not g.passed and "not in its cited sources" in g.detail


def test_computed_citation_supports_a_percentage(
    box: ToolBox, session_factory: SessionFactory
) -> None:
    out = json.loads(box.run("compute", {"metric": "growth", "tickers": ["CHIP"]}))
    c = box.refs[out["results"][0]["ref"]]
    with session_factory() as s:
        g = citation_valid(s, answer("Revenue grew 25.0% [^1].", [c]), num_item("0.25", "ratio"))
    assert g.passed, g.detail


def test_filing_span_supports_text_and_numbers(
    box: ToolBox, session_factory: SessionFactory
) -> None:
    out = json.loads(
        box.run(
            "search_filings",
            {"query": "operating margin accelerators", "ticker": "CHIP", "section": "Item 7"},
        )
    )
    c = box.refs[out["results"][0]["ref"]]
    assert isinstance(c, Citation)
    item = Item(
        id="q",
        category="qualitative",
        question="q",
        sections=[ExpectedSection(ticker="CHIP", section="Item 7")],
    )
    with session_factory() as s:
        ok = citation_valid(s, answer("Operating margin expanded to 30 percent [^1].", [c]), item)
        bad = citation_valid(s, answer("Operating margin expanded to 45 percent [^1].", [c]), item)
        judged = citation_valid(s, answer("Demand was strong [^1].", [c]), item, unsupported=[1])
    assert ok.passed, ok.detail
    assert not bad.passed and "45 percent" in bad.detail
    assert not judged.passed and "judge found unsupported" in judged.detail
    assert section_hit(answer("x [^1]", [c]), item)


def test_no_citations_fails_but_a_bare_refusal_passes(session_factory: SessionFactory) -> None:
    item = Item(id="r", category="refusal", question="q")
    with session_factory() as s:
        assert citation_valid(s, answer("Not in the filings.", [], refused=True), item).passed
        assert not citation_valid(s, answer("Revenue was big.", []), num_item("1", "USD")).passed
        # a refusal that states a number must cite it (review finding)
        uncited = answer("No gross profit; net revenues were $58.28B.", [], refused=True)
        assert not citation_valid(s, uncited, item).passed
    assert has_numbers("Net revenues were $58.28B.") and not has_numbers("Not in FY2025's 10-K.")
    assert not has_numbers("Tesla is not one of the 25 companies covered.")


def test_list_numbers_are_not_checked_as_numbers(
    box: ToolBox, session_factory: SessionFactory
) -> None:
    item = Item(id="q", category="qualitative", question="q")
    text = "Two drivers:\n1. **Revenue.** It was $1.50B [^1].\n2. **Mix.** Demand rose [^1]."
    with session_factory() as s:
        g = citation_valid(s, answer(text, [fact(box)]), item)
    assert g.passed, g.detail
    assert [sent for sent, _ in sentences(text)][1].lstrip().startswith("**Revenue.**")


def test_a_span_in_millions_supports_the_scaled_number() -> None:
    table = (
        "Net revenue | 2024 | 2023\n(In millions, except percentages)\nTotal | $ 51,574 | $ 35,819"
    )
    (n,) = (m for m in extract("Revenue was $51,574 million.") if not m.label)
    assert _span_supports(table, n)
    assert not _span_supports(table.replace("In millions", "In thousands"), n)
    (wrong,) = extract("Revenue was $51,575 million.")
    assert not _span_supports(table, wrong)


# -- refusal -----------------------------------------------------------------------------------


def test_refusal_correct() -> None:
    should = Item(id="r", category="refusal", question="q")
    shouldnt = num_item("1", "USD")
    assert refusal_correct(answer("No.", [], refused=True), should).passed
    assert not refusal_correct(answer("It was $5.", []), should).passed
    assert not refusal_correct(answer("Not in the filings.", [], refused=True), shouldnt).passed
    assert refusal_correct(answer("It was $1.", []), shouldnt).passed


# -- judge -------------------------------------------------------------------------------------


class FakeJudge:
    model = "fake-judge"

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def score(self, prompt: str) -> tuple[JudgeResult, object]:
        self.prompts.append(prompt)
        return JudgeResult(
            correct=4, complete=3, grounded=5, unsupported_sentences=[], rationale="ok"
        ), None


def test_judge_sees_key_points_sentences_and_cited_text(
    box: ToolBox, session_factory: SessionFactory
) -> None:
    c = fact(box)
    item = Item(
        id="q",
        category="qualitative",
        question="How big is CHIP?",
        key_points=["Revenue was $1.5 billion in FY2025"],
    )
    a = answer("CHIP is a chip company. Revenue was $1.50B [^1].", [c])
    judge = FakeJudge()
    with session_factory() as s:
        result, _ = llm_judge(s, judge, item, a)
        prompt = judge_prompt(s, item, a)
    assert (result.correct, result.complete, result.grounded) == (4, 3, 5)
    assert "- Revenue was $1.5 billion in FY2025" in prompt
    assert "[1] CHIP is a chip company." in prompt and "[2] Revenue was $1.50B [^1]." in prompt
    assert "[^1]: XBRL fact us-gaap:Revenues" in prompt and "= 1500000000 USD" in prompt
    # the unmarked first sentence is covered by the marker that ends its paragraph
    assert "[1] CHIP is a chip company.\n    covered by [^1] (from its paragraph or bullet)" in (
        prompt
    )
    assert Decimal(c.value) == 1_500_000_000


class _FlakyMessages:
    """messages.parse: malformed JSON first (raises like the SDK does), then a result."""

    def __init__(self, failures: int) -> None:
        self.failures, self.calls = failures, 0

    def parse(self, **kw: object) -> object:
        self.calls += 1
        if self.calls <= self.failures:
            JudgeResult.model_validate_json('{"correct":4,"complete":')  # raises ValidationError
        usage = type(
            "U",
            (),
            {
                "input_tokens": 1000,
                "output_tokens": 50,
                "cache_creation_input_tokens": None,
                "cache_read_input_tokens": None,
            },
        )()
        result = JudgeResult(
            correct=5, complete=5, grounded=4, unsupported_sentences=[], rationale="ok"
        )
        return type("R", (), {"parsed_output": result, "usage": usage, "stop_reason": "end"})()


def _judge(failures: int) -> tuple[AnthropicJudge, _FlakyMessages]:
    judge = object.__new__(AnthropicJudge)
    msgs = _FlakyMessages(failures)
    judge.model = "claude-sonnet-5-5"
    judge._client = type("C", (), {"messages": msgs})()
    return judge, msgs


def test_judge_retries_once_and_charges_the_lost_attempt() -> None:
    judge, msgs = _judge(failures=1)
    result, usage = judge.score("x" * 300)
    assert msgs.calls == 2 and result.grounded == 4
    # the lost attempt is charged at an upper bound: prompt chars / 3 in, max_tokens out
    assert usage.output_tokens == 50 + 4000  # type: ignore[attr-defined]
    assert usage.input_tokens > 1000  # type: ignore[attr-defined]


def test_judge_gives_up_after_two_malformed_answers() -> None:
    from pydantic import ValidationError

    judge, msgs = _judge(failures=2)
    with pytest.raises(ValidationError):
        judge.score("x")
    assert msgs.calls == 2


# -- which citations cover a sentence (judge) -------------------------------------------------


COVER_TEXT = """Intro claim one. Intro claim two [^1].
The strategy has three elements [^2]:

- First element is X.
- Second element is Y [^4].
- Third element is Z.
Separate paragraph with no cite.
Charge: a charge was taken. It was large [^3]. Trailing note.
| Row | 5 |"""


def test_covering_refs_inherit_within_a_line_and_from_a_lead_in() -> None:
    got = [(refs, how) for _, refs, how in covering_refs(COVER_TEXT)]
    assert got == [
        ([1], "line"),  # the marker at the end of its paragraph
        ([1], "own"),
        ([2], "own"),
        ([2], "lead-in"),  # a list item with no marker takes the lead-in's
        ([4], "own"),
        ([2], "lead-in"),
        ([], ""),  # its own paragraph: nothing covers it
        ([3], "line"),
        ([3], "own"),
        ([3], "line"),  # after the last marker on its line: the one before it
        ([], ""),  # follows a paragraph that is not a lead-in (no colon)
    ]
    # same sentences, same order, as sentences(): the judge's indexes still line up
    assert [s for s, _, _ in covering_refs(COVER_TEXT)] == [s for s, _ in sentences(COVER_TEXT)]


TABLE_TEXT = """**Revenue by segment:**
| Segment | FY2024 | FY2023 |
|---|---|---|
| Cloud | 10 [^1] | 8 [^1] |
| Devices | 5 [^2] | 6 [^2] |
**Outlook**
It depends on demand."""


def test_covering_refs_tables_headings_and_list_introducers() -> None:
    got = [(refs, how) for _, refs, how in covering_refs(TABLE_TEXT)]
    assert got == [
        ([1, 2], "list"),  # a lead-in with no marker: covered by the table it introduces
        ([], "structure"),  # header row
        ([], "structure"),  # |---|
        ([1, 1], "own"),  # one marker per cell
        ([2, 2], "own"),
        ([], "structure"),  # a heading makes no claim
        ([], ""),
    ]


def test_judge_prompt_lists_passages_once_and_marks_uncovered_sentences() -> None:
    prompt = build_judge_prompt("Q?", ["k"], "Covered [^1].\nNot covered.", ["PASSAGE ONE"])
    assert prompt.count("PASSAGE ONE") == 1
    assert "[^1]: PASSAGE ONE" in prompt
    assert "[2] Not covered.\n    covered by: none" in prompt


def test_covering_refs_do_not_reach_past_their_own_list() -> None:
    def how(text: str) -> list[tuple[list[int], str]]:
        return [(refs, h) for _, refs, h in covering_refs(text)]

    # a table after a blank line doesn't inherit an earlier bullet list's lead-in
    table = "Key figures [^2]:\n- Revenue $10B [^1]\n\n| M | V |\n|---|---|\n| E | 3B |"
    assert how(table)[-1] == ([], "")
    # a nested item's lead-in is its parent item, not the top-level lead-in
    nested = "Overview [^1]:\n- Segments [^2]:\n  - Cloud grew.\n- Other."
    assert how(nested)[2:] == [([2], "lead-in"), ([1], "lead-in")]
    # a cited line above a list that doesn't end in a colon is not its lead-in
    assert how("Revenue grew [^1].\n- A detail.")[-1] == ([], "")
    # only the colon sentence is the lead-in: another sentence's marker doesn't pass down
    assert how("Revenue was $10B [^1]. Risks include:\n- Tariffs.")[-1] == ([], "")
    # a list's markers cover only the colon sentence, not the rest of its paragraph
    assert how("Sold phones. Details include:\n- A [^1].") == [
        ([], ""),
        ([1], "list"),
        ([1], "own"),
    ]
    # a bold sentence makes a claim; a bold title doesn't
    assert how("**Adobe treats competition as a major risk.**\n**Outlook**") == [
        ([], ""),
        ([], "structure"),
    ]


def test_rejudge_passages_read_filing_spans_like_the_live_judge(
    box: ToolBox, session_factory: SessionFactory
) -> None:
    out = json.loads(box.run("search_filings", {"query": "operating margin", "ticker": "CHIP"}))
    c = box.refs[out["results"][0]["ref"]]
    assert isinstance(c, Citation)
    stored = describe(c)
    missing = stored.replace(c.accession, "0000000000-00-000000")
    past_end = stored.replace(f"-{c.char_end}:", f"-{c.char_end + 10**8}:")
    with session_factory() as s:
        filing = s.scalars(select(Filing).where(Filing.accession == c.accession)).one()
        filing.period_of_report = dt.date(2025, 12, 31)
        s.flush()
        got = passages(s, [stored, missing, "CHIP revenue = 1 USD", past_end])
        live = _source_text(s, c)
        text = " ".join(resolve(c, s).split())
    assert "for the period ended 2025-12-31" in live
    assert got[3].endswith("] (span does not resolve)")
    # byte-identical to what the live judge sees: the citation's label, then the span
    assert got[0] == live and live.endswith(text) and len(text) > len(c.snippet[:120])
    assert live.startswith(f"[CHIP 10-K filed {c.filed_at}") and f"{c.section}" in live
    assert got[1].endswith("] (span does not resolve)")
    assert got[2] == "CHIP revenue = 1 USD"


def test_judge_passages_carry_the_filing_label_and_computed_inputs(
    box: ToolBox, session_factory: SessionFactory
) -> None:
    """The judge can check 'NVIDIA's fiscal 2026 10-K (filed ...) says' against the label,
    and a computed growth's dollar inputs against its inputs (ADR 0010)."""
    out = json.loads(box.run("search_filings", {"query": "operating margin", "ticker": "CHIP"}))
    c = box.refs[out["results"][0]["ref"]]
    assert isinstance(c, Citation)
    with session_factory() as s:
        no_period = _source_text(s, c)
        filing = s.scalars(select(Filing).where(Filing.accession == c.accession)).one()
        filing.period_of_report = dt.date(2025, 12, 31)
        s.flush()
        text = _source_text(s, c)
        computed = _source_text(s, computed_citation(box))
    assert no_period.startswith(f"[CHIP 10-K filed {c.filed_at}, {c.section}")
    assert text.startswith(
        f"[CHIP 10-K filed {c.filed_at} for the period ended 2025-12-31, {c.section}"
    )
    cc = computed_citation(box)
    assert all(f"{i.label} = {i.value}" in computed for i in cc.inputs) and cc.inputs
    prompt = build_judge_prompt("Q?", ["k"], "X [^1].", [text])
    assert f"[^1]: [CHIP 10-K filed {c.filed_at}" in prompt
    assert "bracketed label" in JUDGE_SYSTEM
