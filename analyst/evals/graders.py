"""Graders: numeric match, citation validity, refusal correctness, LLM judge.

All but the judge are deterministic and check the answer against the database, not
against the agent's own tool output:

- `numeric_match`: the answer's headline number (the first number of the expected unit
  kind) equals the expected value within 0.5% or the rounding it was written with, with a
  consistent sign.
- `citation_valid`: every citation resolves against the DB:
  - a filing span still hashes to its text (`verify`);
  - an XBRL fact exists with that concept, accession and value;
  - a computed value's facts exist with those values.

  Then the citations must *support* the answer. For a numeric item, a citation in the
  headline sentence contains the number: a fact or computed value equal to it, or a filing
  span whose text contains it. For other answers, every sentence with a number must find it
  in a cited span or value, and sentences without numbers go to the judge (LLM fallback).
- `refusal_correct`: refused iff the item is a "should refuse" item.
- `llm_judge`: a judge model scores correct / complete / grounded (1-5) against the gold
  key points and the cited passages, and names unsupported sentences.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Protocol

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from analyst.agent.citations import AnyCitation, ComputedCitation, FactCitation
from analyst.agent.loop import Answer
from analyst.agent.postcheck import MARKER, SENTENCE, Num, blank_list_numbers, extract
from analyst.db.models import Fact, Filing
from analyst.evals.datasets import Item
from analyst.retrieval.citation import Citation, resolve, verify

REL_TOL = Decimal("0.005")
PASSAGE_CHARS = 6000  # of each cited passage, shown to the judge (chunks run to ~4,700)
SPLIT = SENTENCE  # the post-check's splitter: answers are graded sentence by sentence


@dataclass
class Grade:
    passed: bool
    detail: str = ""
    extra: dict[str, object] = field(default_factory=dict)


# -- numeric -----------------------------------------------------------------------------------


def _kind_ok(n: Num, unit: str) -> bool:
    if unit == "ratio":
        return n.kind == "pct"
    if unit == "x":
        return n.kind == "mult" or n.bare
    return n.kind == "amount" and not n.shares  # USD, USD/shares


# "net loss of $2.0 billion", "a loss was $2.0B": the amount right after a loss word
_LOSS_BEFORE = re.compile(r"\bloss(?:es)?\b[^.;\d]{0,20}$", re.IGNORECASE)
_DIGITS = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _significant_digits(raw: str) -> int:
    m = _DIGITS.search(raw)
    return len(m.group(0).replace(",", "").replace(".", "").lstrip("0")) if m else 0


def _close(n: Num, expected: Decimal, unit: str, before: str = "") -> bool:
    """`before`: the answer text just before the number, for "net loss of $X"."""
    exp = expected * 100 if unit == "ratio" else expected
    if n.sign and exp != 0 and (exp > 0) != (n.sign > 0):
        return False
    if not n.sign and exp < 0 and not n.neg_context:
        return False  # a decline written as growth
    if not n.sign and exp > 0 and _LOSS_BEFORE.search(before):
        return False  # a loss written for a positive value
    # Rounding counts for money only when written with 2+ significant digits: "$52 billion"
    # may stand for 52.4B, but "$6" is not an answer for 6.42 EPS.
    money = unit in ("USD", "USD/shares")
    tol = n.tol if not money or _significant_digits(n.raw) >= 2 else Decimal(0)
    diff = abs(n.value - abs(exp))
    return diff <= max(REL_TOL * abs(exp), tol)


def headline(text: str, unit: str) -> Num | None:
    """The first number in the answer of the expected kind (labels like years skipped)."""
    nums = extract(blank_list_numbers(text))
    return next((n for n in nums if not n.label and _kind_ok(n, unit)), None)


def numeric_match(answer: Answer, item: Item) -> Grade:
    assert item.expected is not None and item.unit is not None
    expected = Decimal(item.expected)
    if answer.refused:
        return Grade(False, "refused")
    n = headline(answer.text, item.unit)
    if n is None:
        return Grade(False, "no number of the expected kind")
    at = answer.text.find(n.raw)
    ok = _close(n, expected, item.unit, answer.text[max(0, at - 40) : max(0, at)])
    return Grade(ok, f"headline {n.raw} vs expected {item.expected} {item.unit}", {"got": n.raw})


# -- citations -------------------------------------------------------------------------------


def _fact_ok(s: Session, f: FactCitation) -> bool:
    row = s.get(Fact, f.fact_id)
    return (
        row is not None
        and row.concept == f.concept
        and row.accession == f.accession
        and row.value == Decimal(f.value)
    )


def resolves(s: Session, c: AnyCitation) -> bool:
    if isinstance(c, Citation):
        return verify(c, s)
    if isinstance(c, FactCitation):
        return _fact_ok(s, c)
    return all(_fact_ok(s, f) for f in c.facts)


def _citation_values(s: Session, c: AnyCitation) -> list[Decimal]:
    """Numbers a citation vouches for: a fact's value; a computed value and its inputs."""
    if isinstance(c, FactCitation):
        return [Decimal(c.value)]
    if isinstance(c, ComputedCitation):
        vals = [Decimal(c.value)] if c.value is not None else []
        return (
            vals
            + [Decimal(i.value) for i in c.inputs if i.value]
            + [Decimal(f.value) for f in c.facts]
        )
    return []


_SCALE_WORDS = {Decimal(10**3): "thousands", Decimal(10**6): "millions", Decimal(10**9): "billions"}


def _span_supports(text: str, n: Num) -> bool:
    found = [m for m in extract(text) if m.kind == n.kind]
    if any(abs(m.value - n.value) <= n.tol for m in found):
        return True
    # "$51,574 million" from a table headed "(In millions)" that shows 51,574
    if n.written is None or n.written == 0 or n.written == n.value:
        return False
    word = _SCALE_WORDS.get(n.value / n.written)
    if word is None or not re.search(rf"\bin {word}\b", text, re.IGNORECASE):
        return False
    half = n.tol * n.written / n.value
    return any(abs(m.value - n.written) <= half for m in found)


def _supports_number(s: Session, c: AnyCitation, n: Num) -> bool:
    if isinstance(c, Citation):
        return _span_supports(resolve(c, s), n)
    for v in _citation_values(s, c):
        for cand in (v, v * 100):  # a ratio cited for a percentage
            if abs(n.value - abs(cand)) <= max(n.tol, REL_TOL * abs(cand)):
                return True
    return False


def _figures(text: str, figures_only: bool = False) -> list[Num]:
    """Numbers that need a source: not labels (years, forms, list numbers...). With
    `figures_only`, also not bare counts ("25 companies"): only money, %, multiples."""
    return [m for m in extract(text) if not m.label and not (figures_only and m.bare)]


def has_numbers(text: str) -> bool:
    """A figure a refusal would have to cite ("net revenues were $58.28B"). A bare count
    ("not one of the 25 companies covered") is not one."""
    return bool(_figures(blank_list_numbers(text), figures_only=True))


_LIST_ITEM = re.compile(r"^[ \t]*(?:[-*•][ \t]|\d+[.)][ \t]|\|)")
_LEAD_IN = re.compile(r":\s*(?:\[\^\d+\]\s*)*[*_]*\.?\s*$")  # "...has three elements [^2]:"
_TABLE_RULE = re.compile(r"^\s*\|[\s:|-]+\|\s*$")  # |---|---|
# "# Title", "**Title**", "**Title:**"; not "**A whole sentence.**", which makes a claim
_HEADING = re.compile(r"^\s*(?:#+\s+.*[^.!?\s]|\*\*[^*]*[^*.!?]\*\*|__[^_]*[^_.!?]__)\s*$")


def _sentence_lines(text: str) -> list[tuple[str, list[int], int]]:
    """(sentence, its [^n] markers, the line it is on). The splitter breaks at every
    newline, so a sentence never spans two lines."""
    blanked = blank_list_numbers(text)
    out, start = [], 0
    for m in [*SPLIT.finditer(blanked), None]:
        end = m.start() if m else len(blanked)
        sent = blanked[start:end]
        if sent.strip():
            line = blanked.count("\n", 0, start + len(sent) - len(sent.lstrip()))
            out.append((sent.strip(), [int(x) for x in MARKER.findall(sent)], line))
        if m:
            start = m.end()
    return out


def _list_kind(line: str) -> tuple[str, int] | None:
    """("table" or "item", indent) for a list item or table row, else None."""
    if not _LIST_ITEM.match(line):
        return None
    body = line.lstrip()
    return ("table" if body.startswith("|") else "item", len(line) - len(body))


def _lead_in_line(lines: list[str], ln: int) -> int | None:
    """The line that introduces the list item on line `ln`, or None."""
    kind, indent = _list_kind(lines[ln]) or ("", 0)
    up, crossed_blank = ln - 1, False
    while up >= 0:
        if not lines[up].strip():
            crossed_blank = True
            up -= 1
            continue
        k = _list_kind(lines[up])
        if k is None:
            return up
        if crossed_blank or k[0] != kind:
            return None  # a separate list above: not ours
        if k[1] < indent:
            return up  # the parent item of a nested list
        up -= 1
    return None


def sentences(text: str) -> list[tuple[str, list[int]]]:
    """(sentence, its [^n] markers) for each sentence, table row or list item."""
    return [(sent, refs) for sent, refs, _ in _sentence_lines(text)]


def covering_refs(text: str) -> list[tuple[str, list[int], str]]:
    """(sentence, the citations that cover it, how) for each sentence of `sentences()`.

    Writers put one marker at the end of a paragraph or bullet for all of it, and cite a
    list once on its lead-in line. A reader takes those as covering the unmarked
    sentences, and so does the judge (20 human labels: the judge's grounded score was
    lower on 17 of 20 answers, mostly for exactly these sentences). `how` is:
    - "own": the sentence's own markers;
    - "line": the nearest marked sentence on the same line, after it first, else before;
    - "lead-in": a list item or table row with no marker anywhere on its line takes the
      markers of its lead-in's last sentence, if that sentence ends with a colon. The
      lead-in is found by walking up through items of the same list (same kind, same
      indent); a less-indented item is the parent of a nested list and is its lead-in.
      The walk stops at a blank line between two list items and at a different kind of
      list (table vs bullets), so a list never inherits from an earlier, separate one;
    - "list": a lead-in sentence ending with a colon, with no marker of its own, takes the
      markers of the list or table it introduces;
    - "structure": a heading (a markdown heading or a bold line that isn't a sentence),
      or a table header or separator row: no claim;
    - "": nothing covers it.
    The post-check and the number check in `citation_valid` still use own markers only.
    """
    sents = _sentence_lines(text)
    lines = text.split("\n")
    by_line: dict[int, list[int]] = {}
    for i, (_, _, ln) in enumerate(sents):
        by_line.setdefault(ln, []).append(i)
    out = []
    for i, (sent, refs, ln) in enumerate(sents):
        if refs:
            out.append((sent, refs, "own"))
            continue
        if _TABLE_RULE.match(lines[ln]) or (
            _LIST_ITEM.match(lines[ln])
            and lines[ln].lstrip().startswith("|")
            and ln + 1 < len(lines)
            and _TABLE_RULE.match(lines[ln + 1])
        ):
            out.append((sent, [], "structure"))
            continue
        same = by_line[ln]
        after = [j for j in same if j > i and sents[j][1]]
        before = [j for j in reversed(same) if j < i and sents[j][1]]
        if after or before:
            out.append((sent, sents[(after or before)[0]][1], "line"))
            continue
        if _LIST_ITEM.match(lines[ln]):
            up = _lead_in_line(lines, ln)
            last = by_line.get(up, [])[-1:] if up is not None else []
            lead: list[int] = []
            if last and _LEAD_IN.search(sents[last[0]][0]):
                lead = sorted(set(sents[last[0]][1]))
            out.append((sent, lead, "lead-in" if lead else ""))
            continue
        below: set[int] = set()
        if i == by_line[ln][-1] and _LEAD_IN.search(sent):
            down = ln + 1
            while down < len(lines) and not lines[down].strip():
                down += 1
            while down < len(lines) and _LIST_ITEM.match(lines[down]):
                below |= {r for j in by_line.get(down, []) for r in sents[j][1]}
                down += 1
        if below:
            out.append((sent, sorted(below), "list"))
        else:
            out.append((sent, [], "structure" if _HEADING.match(lines[ln]) else ""))
    return out


def citation_valid(
    s: Session, answer: Answer, item: Item, unsupported: Sequence[int] = ()
) -> Grade:
    """All citations resolve, and they support the answer's numbers (and, through the
    judge's `unsupported` sentence indexes, its claims)."""
    cites = answer.citations
    if answer.refused and not cites and not has_numbers(answer.text):
        return Grade(True, "refusal without citations or numbers", {"resolved": 0, "total": 0})
    bad = [i for i, c in enumerate(cites, 1) if not resolves(s, c)]
    detail = []
    if bad:
        detail.append(f"citations that don't resolve: {bad}")
    if not cites:
        return Grade(False, "no citations", {"resolved": 0, "total": 0})
    unsupported_numbers = []
    for sent, refs in sentences(answer.text):
        cited = [cites[r - 1] for r in refs if 0 < r <= len(cites)]
        for n in _figures(sent, figures_only=item.category == "refusal"):
            if not any(_supports_number(s, c, n) for c in cited):
                unsupported_numbers.append(n.raw)
    if item.category == "numeric" and item.unit:
        head = headline(answer.text, item.unit)
        if head is not None and head.raw in unsupported_numbers:
            detail.append(f"headline {head.raw} not in its cited sources")
    elif unsupported_numbers:
        detail.append(f"numbers not in their cited sources: {unsupported_numbers}")
    if unsupported:
        detail.append(f"claims the judge found unsupported: sentences {list(unsupported)}")
    passed = not detail
    extra = {
        "resolved": len(cites) - len(bad),
        "total": len(cites),
        "unsupported_numbers": unsupported_numbers,
    }
    return Grade(passed, "; ".join(detail) or "all citations resolve and support the answer", extra)


# -- refusal -------------------------------------------------------------------------------


def refusal_correct(answer: Answer, item: Item) -> Grade:
    should = item.category == "refusal"
    ok = answer.refused == should
    return Grade(ok, f"refused={answer.refused}, should refuse={should}")


# -- LLM judge -----------------------------------------------------------------------------


class JudgeResult(BaseModel):
    correct: int = Field(ge=1, le=5, description="Facts agree with the key points; nothing wrong")
    complete: int = Field(ge=1, le=5, description="Covers the key points")
    grounded: int = Field(ge=1, le=5, description="Every claim is supported by its cited passage")
    unsupported_sentences: list[int] = Field(
        description="Indexes (1-based) of answer sentences not supported by their cited passages"
    )
    rationale: str


class Judge(Protocol):
    model: str

    def score(self, prompt: str) -> tuple[JudgeResult, object]:
        """The judge's scores and the raw usage object (for cost)."""
        ...


JUDGE_SYSTEM = """You grade answers from a financial analyst agent against a gold answer.
Score three things from 1 (bad) to 5 (fully meets):
- correct: the answer's facts agree with the gold key points and contain no errors.
- complete: the answer covers the gold key points (wording may differ).
- grounded: each sentence is supported by the passages that cover it.
The cited passages are listed once, by marker. Each answer sentence is followed by the
markers that cover it: its own, or, when it has none, the marker that ends its paragraph or
bullet, the one on the lead-in line of its list, or (for a lead-in) those of the list it
introduces. A reader takes those as covering it, and so do you: judge the sentence against
those passages. A sentence with a factual claim and no covering marker is unsupported;
headings, table headers and connectors make no claim. List the 1-based indexes of
sentences that their covering passages do not support. Be strict and literal about
content; don't reward length.
Each filing passage starts with a bracketed label taken from the citation: company, form,
filing date, period and section. A claim about which filing, date or period a passage comes
from is supported by that label. A computed value lists its inputs, and they support the
figures they show."""


def judge_prompt(s: Session, item: Item, answer: Answer) -> str:
    return build_judge_prompt(
        item.question,
        item.key_points,
        answer.text,
        [_source_text(s, c) for c in answer.citations],
    )


_HOW = {
    "line": "its paragraph or bullet",
    "lead-in": "its list's lead-in",
    "list": "the list it introduces",
}


def build_judge_prompt(
    question: str, key_points: Sequence[str], text: str, passages: Sequence[str]
) -> str:
    """The judge's prompt, from the answer text and each citation's source text in
    marker order. Separate from `judge_prompt` so stored answers can be re-judged."""
    lines = [f"Question: {question}", "", "Gold key points:"]
    lines += [f"- {k}" for k in key_points]
    lines += ["", "Cited passages:"]
    for n, p in enumerate(passages, 1):
        lines.append(f"[^{n}]: {p[:PASSAGE_CHARS]}")
    lines += ["", "Answer, one sentence per line, each followed by the markers that cover it:"]
    for i, (sent, refs, how) in enumerate(covering_refs(text), 1):
        lines.append(f"[{i}] {sent}")
        valid = [r for r in refs if 0 < r <= len(passages)]
        if valid:
            marks = ", ".join(f"[^{r}]" for r in valid)
            src = f" (from {_HOW[how]})" if how in _HOW else ""
            lines.append(f"    covered by {marks}{src}")
        elif how == "structure":
            lines.append("    heading or table header: no claim")
        else:
            lines.append("    covered by: none")
    return "\n".join(lines)


def filing_label(
    s: Session, accession: str, ticker: str, form: str, filed_at: object, section: str, title: str
) -> str:
    """What a reader sees on a filing citation, plus the filing's period: 'NVDA 10-K filed
    2026-02-25 for the period ended 2026-01-25, Item 1A (Risk Factors)'. The judge needs
    it to check claims about which filing or year a passage comes from."""
    period = s.scalar(select(Filing.period_of_report).where(Filing.accession == accession))
    when = f" for the period ended {period}" if period else ""
    where = section if not title or title == section else f"{section} ({title})"
    return f"{ticker} {form} filed {filed_at}{when}, {where}"


def _source_text(s: Session, c: AnyCitation) -> str:
    if isinstance(c, Citation):
        label = filing_label(
            s, c.accession, c.ticker, c.form, c.filed_at, c.section, c.section_title
        )
        try:
            text = " ".join(resolve(c, s).split())
        except (LookupError, ValueError):
            text = "(span does not resolve)"
        return f"[{label}] {text}"
    if isinstance(c, FactCitation):
        period = f"{c.period_start}..{c.period_end}" if c.period_start else f"at {c.period_end}"
        return (
            f"XBRL fact {c.concept} {c.label} = {c.value} {c.unit} ({c.ticker}, {period}, "
            f"{c.form} filed {c.filed_at}, {c.accession})"
        )
    value = c.value if c.value is not None else f"none ({c.note})"
    inputs = "; ".join(f"{i.label} = {i.value}" for i in c.inputs)
    note = f"; note: {c.note}" if c.note and c.value is not None else ""
    return f"Computed {c.label} = {value} {c.unit}: {c.formula}; inputs: {inputs or 'none'}{note}"


def llm_judge(s: Session, judge: Judge, item: Item, answer: Answer) -> tuple[JudgeResult, object]:
    return judge.score(judge_prompt(s, item, answer))


class AnthropicJudge:
    """The real judge: structured output parsed into `JudgeResult`."""

    def __init__(self, model: str | None = None) -> None:
        import anthropic

        from analyst.config import get_settings

        settings = get_settings()
        self.model = model or settings.anthropic_model
        key = settings.anthropic_api_key.get_secret_value() if settings.anthropic_api_key else None
        self._client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()

    def score(self, prompt: str) -> tuple[JudgeResult, object]:
        """One retry if the structured output doesn't parse (seen once in 224: the JSON
        degenerated into repeated `}</br>` until it broke). The SDK raises before handing
        back usage, so a lost attempt is charged at an upper bound (prompt chars / 3 input
        tokens + max_tokens output) to keep `--budget` honest."""
        from types import SimpleNamespace

        from pydantic import ValidationError

        max_tokens = 4000
        lost_in = lost_out = 0
        for attempt in (1, 2):
            try:
                resp = self._client.messages.parse(
                    model=self.model,
                    max_tokens=max_tokens,
                    system=JUDGE_SYSTEM,
                    messages=[{"role": "user", "content": prompt}],
                    output_format=JudgeResult,
                )
            except ValidationError:
                if attempt == 2:
                    raise
                lost_in += (len(JUDGE_SYSTEM) + len(prompt)) // 3
                lost_out += max_tokens
                continue
            parsed = resp.parsed_output
            if parsed is None:
                raise RuntimeError(f"judge returned no parsable output (stop {resp.stop_reason})")
            u = resp.usage
            usage = SimpleNamespace(
                input_tokens=(u.input_tokens or 0) + lost_in,
                output_tokens=(u.output_tokens or 0) + lost_out,
                cache_creation_input_tokens=u.cache_creation_input_tokens or 0,
                cache_read_input_tokens=u.cache_read_input_tokens or 0,
            )
            return parsed, usage
        raise AssertionError("unreachable")


def section_hit(answer: Answer, item: Item) -> bool:
    """An expected (ticker, section) is among the answer's filing citations."""
    want = {(e.ticker, e.section) for e in item.sections}
    got = {(c.ticker, c.section) for c in answer.citations if isinstance(c, Citation)}
    return bool(want & got)
