"""Ablation table for the README, from saved eval runs (no model calls).

    uv run python scripts/ablation_table.py BASELINE NO_SEARCH NO_POSTCHECK VECTOR_ONLY  # run dirs

The ablations run on the 60 ids in `evals/baseline/ablation_ids.txt`. The "none" row is the
full baseline run restricted to those same ids, so every row grades the same items.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from analyst.evals.run import QUAL_PASS, Config, ItemResult, summarize

IDS = Path("evals/baseline/ablation_ids.txt")
COLS = [
    ("accuracy", "Overall"),
    ("numeric_accuracy", "Numeric"),
    ("qualitative_pass", "Qualitative pass"),
    ("judge_pass", "Judge-only pass"),
    ("section_hit", "Expected section cited"),
    ("refusal_accuracy", "Refusal recall"),
    ("refusal_precision", "Refusal precision"),
    ("citation_valid", "Citation valid"),
]


def load(run_dir: Path, ids: set[str]) -> tuple[list[ItemResult], dict]:
    lines = (run_dir / "results.jsonl").read_text(encoding="utf-8").splitlines()
    results = [ItemResult.model_validate_json(x) for x in lines if x.strip()]
    meta = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    return [r for r in results if r.id in ids], meta


def cell(v: float | None) -> str:
    return "n/a" if v is None else f"{v:.1%}"


def main(dirs: list[str]) -> None:
    ids = set(IDS.read_text(encoding="utf-8").strip().split(","))
    head = ["Ablation", *[c[1] for c in COLS], "p50 latency", "$/query", "graded"]
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for d in dirs:
        results, meta = load(Path(d), ids)
        s = summarize(results, Config(datasets=meta["datasets"], ablation=meta["ablation"]))
        # qualitative pass on the judge alone (correct and grounded >= 4), before the
        # citation check, so the table still shows what each component does to answers
        qual = [r for r in results if r.category == "qualitative" and r.status == "graded"]
        judged = [
            bool(r.judge and r.judge["correct"] >= QUAL_PASS and r.judge["grounded"] >= QUAL_PASS)
            for r in qual
        ]
        s["judge_pass"] = sum(judged) / len(judged) if judged else None
        row = [meta["ablation"], *[cell(s.get(k)) for k, _ in COLS]]
        row += [f"{s['latency_p50_s']} s", f"${s['cost_per_query_usd']}"]
        row.append(f"{s['graded']}/{len(ids)}")
        print("| " + " | ".join(row) + " |")


if __name__ == "__main__":
    main(sys.argv[1:])
