# 0009. The judge reads a citation the way a person does

- Status: accepted
- Date: 2026-12-03
- Part: 5

## Context

The 20 human labels (`evals/human_labels.csv`) measured how well the LLM judge agrees with a
person. On `correct` and `complete` it agreed closely. On `grounded` it did not: it scored
lower than the human on 17 of 20 answers and never higher, and passed 7 of 20 answers where
the human passed 19.

The judge's rationales showed why. Its prompt said "a sentence with no citation and a factual
claim is unsupported", and it saw each sentence with only its own markers. The agent often
puts one marker at the end of a paragraph or bullet for all of it, or cites a list once on its
lead-in line. A reader takes those as covering the unmarked sentences; the judge flagged them
(72 flagged sentences across the 20 answers). Under the strict pass rule (any flagged sentence
fails `citation_valid`), this held the qualitative pass rate at 6.9%.

## Options

1. **Keep the judge, report the gap.** Honest, but the headline qualitative number would
   mostly measure citation layout, not grounding.
2. **Loosen the pass rule** (e.g. allow one flagged sentence). Hides real unsupported claims
   along with the layout ones.
3. **Tell the judge which citations cover each sentence.** A deterministic rule decides
   coverage, so it is testable; the judge still decides whether the passage supports the
   sentence.

## Decision

Option 3, in `graders.covering_refs` and `build_judge_prompt`:

- an unmarked sentence is covered by the nearest marker on its line (after it first);
- a list item or table row with no marker takes its lead-in's markers, if the lead-in ends
  with a colon;
- a lead-in with no marker is covered by the markers of the list or table it introduces;
- headings and table header rows are marked "no claim";
- each cited passage is listed once (up to 6,000 characters, was 3,000 per mention; chunks
  run to about 4,700).

The rules stay narrow (part-reviewer findings): a lead-in is only the colon-ended sentence that
directly introduces a list, a list doesn't inherit across a blank line from an earlier, separate
list, a nested item takes its parent item's markers, and a bold line that ends like a sentence
is a claim, not a heading.

The post-check and the number check in `citation_valid` are unchanged: a number still needs a
marker in its own sentence.

**The numbers that decided it.** The same 20 stored answers, re-judged live
(`python -m analyst.evals.human_labels rejudge`, $0.29):

| vs the human | Old judge | New judge |
|---|---|---|
| grounded exact / within 1 | 15% / 80% | 25% / 90% |
| grounded mean abs. difference | 1.05 | 0.85 |
| correct mean abs. difference | 0.55 | 0.50 |
| pass/fail agreement | 40% (judge passes 7) | 55% (judge passes 10) |
| sentences flagged | 72 | 35 |
| complete exact | 85% | 75% |
| correct within 1 | 95% | 90% |

Two measures got slightly worse (the last two rows). The 72 are the old judge's
`unsupported_sentences` in the 2026-12-01 run the labels came from; `rejudge` shows fact and
computed citations as their stored description, which is close to but not byte-identical with
what the live judge sees.

About 13 of the 35 still flagged (counted by reading them) are the agent commenting on its
own search ("the excerpt cuts off", "I didn't retrieve"); the judge is right about those and
the human was lenient.

Full live run, same dataset and agent code (`evals/baseline/`, $2.83). This is a fresh agent
run, and it is the first to apply grader fixes #2 and #7, so the change is not all the judge;
the 20-answer re-judge above is the judge-only comparison:

| | Before (2026-12-01, regraded) | After |
|---|---|---|
| Overall accuracy | 87.9% | 90.6% |
| Qualitative pass | 6.9% (2/29) | 30.0% (9/30) |
| Judge means (correct / complete / grounded) | 4.59 / 4.72 / 3.48 | 4.5 / 4.57 / 3.93 |
| Citation valid | 87.0% | 90.0% |
| Numeric / refusal accuracy | 100% / 100% | 100% / 100% |

**Rejected in the same change: an agent prompt rule against retrieval commentary.** With it,
the full run (`evals/results/20261203-193419-all-none`, not committed) fell to 98.3% numeric and
93.8% refusal precision. Re-asked three times each,
Intuit's revenue growth failed 3 of 3 with the new prompt (the headline percentage lost its
marker and the repair turn didn't restore it) and passed 3 of 3 with the old one. Reverted;
it needs its own evaluation.

## Consequences

- The qualitative pass rate now measures grounding more than layout. It is still strict: of
  the 12 answers that the judge passes but `citation_valid` fails, 11 fail only on a single
  flagged sentence, and in 5 of those it is sentence 1, an uncited opening summary. Having
  the agent cite its opening sentence is the next fix to try.
- The narrowing after review changed coverage for 1 of 87 judged answers in the stored runs
  (Adobe's answer in the vector-only ablation), so that row's judge score was given under the
  earlier rule. The baseline, the smoke recording and the 20 labels are unaffected.
- The coverage rule is tuned on the same 20 answers it was measured on. A second labeled set
  would show whether it generalises.
- The judge prompt changed, so the CI smoke recording was re-recorded ($0.25) and the
  `smoke@seed` floors raised to its values (accuracy 0.95, qualitative pass 0.6667, citation
  valid 0.9333), per ADR 0007.
- `rejudge` re-scores the labeled answers with any future judge prompt for about $0.30, so a
  judge change can be checked against the human before a full run.
