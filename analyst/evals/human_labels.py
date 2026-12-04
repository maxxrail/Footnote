"""Human labels for the LLM judge: make the labeling sheet, then measure agreement.

    uv run python -m analyst.evals.human_labels make --from evals/results/<run>/results.jsonl
    # fill in evals/human_labels.csv (correct, complete, grounded: 1-5) in Excel
    uv run python -m analyst.evals.human_labels agreement

`make` picks 20 judged qualitative answers from a run. It writes
`analyst/evals/datasets/human_labels.jsonl`, the record with the judge's scores and empty
human scores, and `evals/human_labels.csv` for labeling. The CSV hides the judge's scores
so they don't anchor the labeler.

`rejudge` scores the same 20 answers again with the current judge prompt (live, about
$0.30), keeping the first judge's scores under `judge_v1`; run `agreement` after it.

`agreement` reads the filled CSV, stores the human scores in the JSONL, and reports per
dimension:
- how many items are labeled;
- exact agreement and agreement within one point;
- the mean absolute difference;
- pass/fail agreement (>= 4, the runner's pass line).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from analyst.db.models import FilingText
from analyst.evals.datasets import DATASETS, load
from analyst.evals.graders import Judge, build_judge_prompt, filing_label

LABELS = DATASETS / "human_labels.jsonl"
SHEET = Path("evals/human_labels.csv")
DIMS = ("correct", "complete", "grounded")
N = 20
PASS = 4


def make(results: Path, labels: Path = LABELS, sheet: Path = SHEET, n: int = N) -> int:
    rows = [json.loads(line) for line in results.read_text(encoding="utf-8").splitlines() if line]
    judged = sorted(
        (r for r in rows if r["category"] == "qualitative" and r.get("judge")),
        key=lambda r: r["id"],
    )[:n]
    gold = {it.id: it for it in load(["qualitative"])}
    records = [
        {
            "id": r["id"],
            "question": r["question"],
            "key_points": gold[r["id"]].key_points,
            "answer": r["answer"],
            "citations": r["citations"],
            "judge": {d: r["judge"][d] for d in DIMS},
            "human": {d: None for d in DIMS},
        }
        for r in judged
    ]
    labels.parent.mkdir(parents=True, exist_ok=True)
    labels.write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in records) + "\n", encoding="utf-8"
    )
    sheet.parent.mkdir(parents=True, exist_ok=True)
    with sheet.open("w", newline="", encoding="utf-8-sig") as f:  # BOM: Excel reads UTF-8
        w = csv.writer(f)
        w.writerow(["id", "question", "gold key points", "answer", "sources", *DIMS])
        for x in records:
            w.writerow(
                [
                    x["id"],
                    x["question"],
                    "\n".join(f"- {k}" for k in x["key_points"]),
                    x["answer"],
                    "\n".join(x["citations"]),
                    "",
                    "",
                    "",
                ]
            )
    return len(records)


def read_sheet(sheet: Path) -> dict[str, dict[str, int]]:
    out = {}
    with sheet.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            scores = {d: row.get(d, "").strip() for d in DIMS}
            if all(scores.values()):
                vals = {d: int(v) for d, v in scores.items()}
                if not all(1 <= v <= 5 for v in vals.values()):
                    raise ValueError(f"{row['id']}: scores must be 1-5, got {vals}")
                out[row["id"]] = vals
    return out


def agreement(records: Sequence[dict[str, Any]]) -> dict[str, dict[str, float | int | None]]:
    report: dict[str, dict[str, float | int | None]] = {}
    labeled = [r for r in records if all(r["human"].get(d) is not None for d in DIMS)]
    for d in (*DIMS, "pass"):
        if d == "pass":
            pairs = [(_passes(r["judge"]), _passes(r["human"])) for r in labeled]
            same = [a == b for a, b in pairs]
            report[d] = {"n": len(pairs), "agree": _rate(same)}
            continue
        diffs = [abs(r["judge"][d] - r["human"][d]) for r in labeled]
        report[d] = {
            "n": len(diffs),
            "exact": _rate([x == 0 for x in diffs]),
            "within_1": _rate([x <= 1 for x in diffs]),
            "mean_abs_diff": round(statistics.mean(diffs), 2) if diffs else None,
        }
    return report


def _passes(scores: dict[str, int]) -> bool:
    return scores["correct"] >= PASS and scores["grounded"] >= PASS


def _rate(xs: Sequence[bool]) -> float | None:
    return round(sum(xs) / len(xs), 3) if xs else None


_HEAD = re.compile(
    r"^(?P<ticker>\S+) (?P<form>\S+) filed (?P<filed>\S+), (?P<section>.+?) \((?P<title>.*)\), "
    r"accession (?P<acc>\S+), chars (?P<a>\d+)-(?P<b>\d+)$"
)


def passages(s: Session, citations: Sequence[str]) -> list[str]:
    """Each stored citation's source text, as the judge sees it. A filing citation's span
    is read from `filing_texts` under the same label the live judge gives it; a fact or
    computed citation is its own description (the live judge also sees a computed value's
    inputs, which the stored description lacks)."""
    out = []
    for c in citations:
        m = _HEAD.match(c.split(': "', 1)[0])
        if not m:
            out.append(c)
            continue
        acc, a, b = m["acc"], int(m["a"]), int(m["b"])
        label = filing_label(s, acc, m["ticker"], m["form"], m["filed"], m["section"], m["title"])
        text = s.scalar(select(FilingText.text).where(FilingText.accession == acc))
        ok = text is not None and 0 <= a < b <= len(text)  # as `resolve` checks the span
        span = " ".join(text[a:b].split()) if ok and text else "(span does not resolve)"
        out.append(f"[{label}] {span}")
    return out


def rejudge(s: Session, records: Sequence[dict[str, Any]], judge: Judge) -> list[object]:
    """Score the labeled answers again with the current judge prompt, in place. The first
    judge's scores are kept once, under `judge_v1`. Returns the usage objects."""
    usages: list[object] = []
    for r in records:
        prompt = build_judge_prompt(
            r["question"], r["key_points"], r["answer"], passages(s, r["citations"])
        )
        result, usage = judge.score(prompt)
        usages.append(usage)
        r.setdefault("judge_v1", r["judge"])
        r["judge"] = {d: getattr(result, d) for d in DIMS}
        r["judge_unsupported"] = result.unsupported_sentences
    return usages


def _write(records: Sequence[dict[str, Any]], labels: Path = LABELS) -> None:
    labels.write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in records) + "\n", encoding="utf-8"
    )


def main(argv: Sequence[str] | None = None) -> int:  # pragma: no cover - CLI
    ap = argparse.ArgumentParser(prog="python -m analyst.evals.human_labels")
    sub = ap.add_subparsers(dest="cmd", required=True)
    mk = sub.add_parser("make")
    mk.add_argument("--from", dest="results", type=Path, required=True)
    sub.add_parser("agreement")
    rj = sub.add_parser("rejudge", help="re-score the labeled answers with the live judge")
    rj.add_argument("--model", help="judge model (default: ANTHROPIC_MODEL)")
    args = ap.parse_args(argv)
    if args.cmd == "make":
        print(f"{make(args.results)} items -> {LABELS} and {SHEET} (fill in the CSV)")
        return 0
    records = [json.loads(x) for x in LABELS.read_text(encoding="utf-8").splitlines() if x]
    if args.cmd == "rejudge":
        from analyst.db.session import session_scope
        from analyst.evals.graders import AnthropicJudge
        from analyst.llm.client import cost_usd

        judge = AnthropicJudge(args.model)
        with session_scope() as s:
            usages = rejudge(s, records, judge)
        _write(records)
        costs = [
            cost_usd(judge.model, getattr(u, "input_tokens", 0), getattr(u, "output_tokens", 0))
            for u in usages
        ]
        spent = "unknown" if None in costs else f"${sum(c for c in costs if c is not None):.4f}"
        print(f"re-judged {len(records)} answers with {judge.model}, {spent}")
    if SHEET.exists():
        human = read_sheet(SHEET)
        for r in records:
            if r["id"] in human:
                r["human"] = human[r["id"]]
        LABELS.write_text(
            "\n".join(json.dumps(x, ensure_ascii=False) for x in records) + "\n", encoding="utf-8"
        )
    rep = agreement(records)
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
