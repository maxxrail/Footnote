"""Which citations cover each sentence of an answer, and the sentences no citation covers.

Shared by the agent's post-check (ADR 0011: a factual sentence needs a covering citation, and
the answer describes the filings, not the search) and the eval judge (ADR 0009: the judge is
told which markers cover each sentence), so both read citations the same way.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from analyst.agent.postcheck import MARKER, SENTENCE, blank_list_numbers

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
    for m in [*SENTENCE.finditer(blanked), None]:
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


# -- what the post-check flags -------------------------------------------------------------

# The agent describing its search instead of the filings ("the excerpt I retrieved cuts off",
# "I didn't see the rest"). Flagged even with a marker: no passage supports it, and in the
# baseline runs it was sometimes false (the passage did state what it said was missing).
SEARCH_TALK = re.compile(
    r"\b(?:excerpts?|passages?|chunks?|search(?:es)?|results?|text|sections?)\s+(?:that\s+)?"
    r"(?:I|we)\s+(?:retrieved|returned|found|pulled|saw|read|searched|checked)\b"
    r"|\b(?:I|we)\s+(?:retrieved|pulled|searched)\b"
    r"|\b(?:excerpts?|passages?|chunks?)\s+(?:I\s+)?(?:retrieved|returned)\b"
    r"|\bsearch\s+(?:excerpts?|results?)\b"
    # "I", not "we": a filing's own "we could not access the markets" is a claim
    r"|\bI\s+(?:did\s+not|didn't|could\s+not|couldn't|have\s+not|haven't|was\s+not|"
    r"wasn't|cannot|can't)\s+(?:see|retrieve|find|check|fetch|verify|confirm|locate|access|"
    r"state|tell|say)\b"
    # "cut off" / "truncated" only beside the search's own nouns: "export controls cut off
    # sales [^1]" is a claim about the business
    r"|^(?=.*\b(?:excerpts?|passages?|chunks?|retrieved|text\s+I)\b)"
    r".*\b(?:(?:cut|cuts)\s+off|truncated)\b"
    r"|\b(?:excerpts?|passages?|chunks?)\s+(?:do(?:es)?\s+not|do(?:es)?n't|did\s+not|didn't)\s+"
    r"(?:include|show|cover|contain|describe|state|mention|say|give|list)\b",
    re.IGNORECASE,
)
# A plain statement that the corpus lacks something is allowed without a citation: the
# system prompt asks for exactly that ("say 'not in the filings' plainly").
_ABSENCE = re.compile(
    # "not in the filings I retrieved" is still the plain statement the repair asks for
    r"\bnot\s+in\s+the\s+(?:filings?|corpus|data)"
    r"(?:\s+(?:that\s+)?I\s+(?:retrieved|searched|found|have|checked))?\b|\b(?:isn't|is\s+not|aren't|are\s+not)\s+"
    r"(?:in\s+the\s+universe|covered)\b|\boutside\s+the\s+(?:universe|corpus)\b",
    re.IGNORECASE,
)
_WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")
MIN_CLAIM_WORDS = 4  # "In short:", "Key points:" are connectors, not claims


@dataclass
class ClaimProblems:
    uncovered: list[str] = field(default_factory=list)  # a claim no citation covers
    search_talk: list[str] = field(default_factory=list)  # about the search, not the filings


def claim_problems(text: str) -> ClaimProblems:
    """Sentences the post-check sends back for repair (ADR 0011). Numbers are checked
    separately (`postcheck.check`); this is about sentences without a covering citation,
    as `covering_refs` (and the eval judge) reads them."""
    out = ClaimProblems()
    for sent, refs, how in covering_refs(text):
        if SEARCH_TALK.search(_ABSENCE.sub("", sent)):
            out.search_talk.append(sent)
        elif (
            not refs
            and how != "structure"
            and len(_WORD.findall(MARKER.sub("", sent))) >= MIN_CLAIM_WORDS
            and not _ABSENCE.search(sent)
        ):
            out.uncovered.append(sent)
    return out
