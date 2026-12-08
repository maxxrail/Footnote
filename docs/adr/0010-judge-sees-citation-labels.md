# 0010. The judge sees a citation's label, not only its text

- Status: accepted
- Date: 2026-12-03
- Part: 5

## Context

After ADR 0009, 12 of the 21 baseline answers with a flagged sentence had the first one
flagged, usually an opening summary. The plan was to have the agent cite its opening sentence. Reading
the judge's rationales first showed that about half of those flags were the judge's fault:

- A filing passage reached the judge as bare text. The agent writes "Micron's fiscal 2025 10-K
  (filed 2025-10-03) says…", which is true and is on the citation a reader sees, but the judge
  flagged it: "Sentence 1 adds the filing date 2025-10-03, which [^1] does not support." The
  same blind spot produced "attributed to the wrong year's filing" flags (Autodesk, Adobe).
- A computed citation reached the judge as its value and formula only. ADI's "revenue fell
  23.4%, from $12.31B to $9.43B [^1]" was flagged because the passage didn't show the inputs
  the growth was computed from.

## Options

1. **Agent prompt: cite the opening sentence.** Targets the symptom; doesn't fix the judge.
2. **Give the judge each citation's label** (company, form, filing date, period of report,
   section) and a computed value's inputs, and tell it that the label supports claims about
   which filing, date or period a passage comes from.

## Decision

Option 2, in `graders._source_text` and `graders.filing_label`. A filing passage now starts
`[NVDA 10-K filed 2026-02-25 for the period ended 2026-01-25, Item 1A (Risk Factors)]`; a fact
shows its ticker, period and filing date; a computed value lists `inputs: label = value; …`.
Everything in the label is on the citation a reader sees except the period of report, which
comes from `filings.period_of_report` so the judge can check "fiscal 2025" claims.
`human_labels rejudge` builds the same label from the stored citation string, so it matches
the live judge for filing passages (tested byte for byte).

`--regrade RUN --rejudge` (new) scores a saved run's answers with the live judge and makes no
agent calls, so a judge change is measured on the same answers instead of a fresh agent run.
An item whose judge call fails keeps its stored result (with an error note), and an answer
saved without its citation objects (runs before `--regrade` existed) keeps its stored scores
rather than being judged against no passages (part-reviewer findings).

**The numbers that decided it.** The 20 human labels, same answers, re-judged ($0.30). The ADR 0009 column is the `judge` field
of `human_labels.jsonl` at commit 465d0ee; the file now holds this judge's scores (the first
judge's stay under `judge_v1`):

| vs the human | ADR 0009 judge | This judge |
|---|---|---|
| pass/fail agreement | 55% (judge passes 10) | 70% (judge passes 13) |
| grounded exact / within 1 | 25% / 90% | 50% / 100% |
| grounded mean abs. difference | 0.85 | 0.50 |
| correct exact / within 1 | 60% / 90% | 55% / 95% |
| complete exact / within 1 | 75% / 100% | 70% / 95% |
| sentences flagged | 35 | 21 |

The baseline run's stored answers, re-judged (`evals/baseline/`, $0.45):

| | ADR 0009 judge | This judge |
|---|---|---|
| Overall accuracy | 90.6% | 91.5% |
| Qualitative pass | 30.0% (9/30) | 36.7% (11/30) |
| Judge-only pass (correct and grounded ≥ 4) | 70.0% (21/30) | 83.3% (25/30) |
| Judge means (correct / complete / grounded) | 4.5 / 4.57 / 3.93 | 4.63 / 4.57 / 4.17 |
| Flagged sentences: the first one / others | 12 / 27 | 5 / 19 |
| Citation valid | 90.0% | 90.9% |

The ablation runs were re-judged the same way ($0.39); only vector-only moved (5 → 6 of 16
qualitative), and every row now uses one judge, which ends ADR 0009's 1-of-87 caveat.

**Rejected in the same change: the opening-sentence prompt rule** ("an opening sentence that
summarizes the answer is a claim too: put on it the markers of the sources it summarizes").
Three runs of the 30 qualitative items with each prompt, all graded by this judge (run
directories, not committed: current = `20261203-194136-all-none-rejudged`, `-234120-`,
`-234140-qualitative-none`; with the rule = `20261203-232816-qualitative-none-rejudged`,
`-234351-`, `-234406-qualitative-none`; the run files don't record the prompt):

| Prompt | Qualitative pass per run | Flagged first sentences per run |
|---|---|---|
| current | 36.7%, 30.0%, 20.0% | 5, 5, 6 |
| + opening-sentence rule | 46.7%, 30.0%, 26.7% | 4, 7, 6 |

It doesn't reduce what it targets (17 flagged first sentences with it, 16 without). Its mean
pass rate is higher (34.4% vs 28.9%, and it is ahead or level run for run), but 5.6 points is
well inside the run-to-run swing below, and a prompt change also needs a full run for the
numeric and refusal items (ADR 0009's rejected rule broke one). Not shipped; it would need
more runs to show a real gain.

## Consequences

- **A single run can't measure a small change in qualitative pass.** The same agent and judge
  on the same 30 questions gave 20.0% to 36.7% (and 26.7% to 46.7% for the other prompt). An
  agent change needs several runs, or a larger qualitative set, before it can claim a gain of
  less than about 15 points. Numeric and refusal items are stable by comparison.
- What still fails is mostly real: of the 14 answers the judge passes that fail the citation
  check, 13 fail on one sentence; 4 of those are the agent describing its own search ("the
  excerpts I retrieved don't include…") and 3 are an uncited opening sentence.
- The judge prompt changed, so the CI smoke run was re-recorded ($0.24). It scored the same as
  the floors set in ADR 0009, which stay as they are.
- `rejudge` and `--rejudge` see a fact or computed citation slightly differently: `rejudge`
  reads the stored description (no computed inputs, no fact filing date), `--rejudge` and the
  live judge the full citation object. Filing passages match byte for byte.
- The label change is still tuned and measured on the same 20 labeled answers (ADR 0009's
  caveat stands).
