"""A citation into a filing's stored text, and the resolver that verifies it.

`resolve(citation)` returns exactly `filing_texts.text[char_start:char_end]`, so any
citation the agent emits can be checked later (Part 5's citation grader uses it).
"""

from __future__ import annotations

import datetime as dt
import hashlib

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from analyst.db.models import FilingText
from analyst.db.session import session_scope

ELLIPSIS = "…"


class Citation(BaseModel):
    accession: str = Field(description="SEC accession number, e.g. 0000320193-25-000079")
    form: str
    filed_at: dt.date
    company: str
    ticker: str
    cik: int
    section: str = Field(description='"Item 1A", "Part I, Item 2", or "Cover"')
    section_title: str
    char_start: int = Field(description="offset into filing_texts.text (0-based, inclusive)")
    char_end: int = Field(description="offset into filing_texts.text (exclusive)")
    snippet: str = Field(description="start of the cited text, possibly cut with an ellipsis")
    text_sha256: str = Field(description="sha256 of the exact cited text (UTF-8), for verify()")
    url: str = Field(description="the filing's primary document on sec.gov")
    chunk_id: int | None = None
    score: float | None = None


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_snippet(text: str, limit: int = 300) -> str:
    """The first `limit` chars of `text`, cut at a word boundary, ellipsis if cut."""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    space = cut.rfind(" ")
    if space > limit // 2:
        cut = cut[:space]
    return cut.rstrip() + ELLIPSIS


def cut_at_word(text: str, limit: int) -> str:
    """`text` up to `limit` chars, ending at whitespace when that keeps at least half."""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    space = max(cut.rfind(" "), cut.rfind("\n"))
    return cut[:space] if space > limit // 2 else cut


def shown(citation: Citation, text: str, limit: int) -> tuple[Citation, str]:
    """The citation narrowed to the part of `text` (its full cited text) the model is shown.

    A citation must cover only what the agent read: when an 800-token chunk was cited but
    only its first 1,500 characters were shown, the judge and the reader saw text the agent
    never had (ADR 0012)."""
    if len(text) <= limit:
        return citation, text
    part = cut_at_word(text, limit).rstrip()
    narrowed = citation.model_copy(
        update={
            "char_end": citation.char_start + len(part),
            "snippet": make_snippet(part),
            "text_sha256": text_hash(part),
        }
    )
    return narrowed, part


def resolve_span(session: Session, accession: str, char_start: int, char_end: int) -> str:
    if char_start < 0 or char_end < char_start:
        raise ValueError(f"bad span {char_start}:{char_end}")
    # Postgres substr is 1-based and counts characters (code points), like Python slicing.
    row = session.execute(
        select(
            func.substr(FilingText.text, char_start + 1, char_end - char_start),
            func.length(FilingText.text),
        ).where(FilingText.accession == accession)
    ).one_or_none()
    if row is None:
        raise LookupError(f"no stored text for filing {accession}")
    text, length = row
    if char_end > length:
        raise ValueError(f"span {char_start}:{char_end} past end of filing text ({length})")
    return str(text)


def resolve(citation: Citation, session: Session | None = None) -> str:
    """The exact cited text: `filing_texts.text[char_start:char_end]`."""
    if session is not None:
        return resolve_span(session, citation.accession, citation.char_start, citation.char_end)
    with session_scope() as s:
        return resolve_span(s, citation.accession, citation.char_start, citation.char_end)


def verify(citation: Citation, session: Session | None = None) -> bool:
    """True if the span exists, its text hashes to `text_sha256` (so a moved start *or*
    end fails) and starts with the citation's snippet."""
    try:
        text = resolve(citation, session)
    except (LookupError, ValueError):
        return False
    return text_hash(text) == citation.text_sha256 and text.startswith(
        citation.snippet.removesuffix(ELLIPSIS)
    )
