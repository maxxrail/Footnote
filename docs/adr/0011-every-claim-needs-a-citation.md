# 0011. The post-check sends back uncited claims and talk about the search

- Status: accepted
- Date: 2026-12-08
- Part: 5

## Context

After ADR 0010, most qualitative failures had right facts (judge correct ≥ 4) but at least one
sentence the judge called unsupported. Two kinds kept coming back, and the agent's post-check
caught neither, because it only checked numbers (ADR 0005):

- **A factual sentence with no covering citation**, often an opening summary ("Demand for data
  center products drove the year.").
- **The agent describing its search instead of the filings**: "the excerpt I retrieved cuts off
  before…", "I could not find the segment split". No passage supports that kind of sentence, and
  in the baseline it was sometimes false (the passage did state what the agent said was
  missing).

Asking for this in the prompt had already failed twice: a "no retrieval commentary" rule broke
an INTU numeric answer (ADR 0009), and a "cite the opening sentence" rule made no difference over
three runs (ADR 0010).

## Options

1. **More prompt rules.** Tried twice; no measurable effect, and one broke a numeric item.
2. **Check sentences in the post-check, and use the repair turn the loop already has.** Costs
   nothing extra when the answer is clean; a flagged answer gets the one repair turn it would
   get for a bad number.
3. **Strip the flagged sentences after the fact.** Deterministic, but deleting a sentence can
   leave a paragraph that no longer reads, and an uncited claim that is true loses its content
   instead of gaining a citation.

## Decision

Option 2. `analyst/agent/coverage.py` now holds the coverage rules the judge got in ADR 0009
(a marker covers its sentence, the rest of its paragraph or bullet, and a list's lead-in covers
its items), so the agent and the judge read citations the same way. On top of them,
`claim_problems` flags:

- an **uncovered** sentence: no covering marker, at least 4 words, not a heading, table rule or
  list structure, and not a plain "not in the filings" statement (the system prompt asks for
  that one);
- **search talk** (`SEARCH_TALK`), even when it carries a marker. "Cut off" and "truncated"
  count only in a sentence that mentions the excerpts, passages or what was retrieved, and only
  "I could not…", not "we", so a filing's own words ("export controls cut off sales", "we could
  not access the markets") are claims. "Not in the filings I retrieved" is the plain absence
  statement and is allowed.

Refusals are not checked for sentences. The flagged sentences go back in the same single repair
turn as number problems. When the numbers passed, the message adds "this is a wording fix: keep
`refused` as it was, and every number and its marker as they are". It doesn't add that when a
number also has to change, because the two instructions would contradict each other. What is still flagged after the repair is returned in
`Answer.uncited_claims`. On its own it doesn't lower confidence, because these are wording
problems, not wrong figures.

**A wording repair can't make the answer worse.** During development one sentence-only repair
turned a correct PNC answer into a refusal. If the first answer's numbers passed and the repaired
answer fails the number check or changes `refused`, the first answer is kept
(`trace.kept_first`). This also covers a repair answered in plain text instead of
`submit_answer`. A repair asked for because of a bad number is accepted as before, even if it
ends in a refusal.

Leftover `uncited_claims` are shown wherever the number flags are: the CLI
("SENTENCES WITHOUT A CITATION"), the workflow reports, and a badge in the web UI.

**The numbers.** Three runs of the 30 qualitative items before (ADR 0010's comparison runs) and
four after, all with the ADR 0010 judge and `claude-sonnet-5-5`:

| | Qualitative pass per run | Mean |
|---|---|---|
| Before | 36.7%, 30.0%, 20.0% | 28.9% |
| After | 43.3%, 40.0%, 40.0%, 30.0% | 38.3% |

The 30.0% run is the new full baseline; the other three are qualitative-only runs. Two of those
finished in the same second and wrote to one results directory, so only one of their per-question
results survives (the run directory name now gets `-2`, `-3`… when it is taken). Paired by
question over the three "after" runs with stored results: 9 questions pass more often, 3 less
often, 18 the same (sign-flip test, one-sided p ≈ 0.10).

What it targets dropped clearly. Re-checking each run's final answers with `claim_problems`,
the answers with an uncovered claim or search talk went from 13, 15 and 13 out of 30 to 3, 3
and 7. The narrower search-talk rule above came from the review after these runs. Re-counted
with it, the numbers are 13, 15 and 13 before and 3, 2 and 3 after. Search talk alone went from
8, 11 and 11 to 3, 2 and 1.

New full baseline (224 items, 2026-12-08): 90.6% overall (committed baseline before: 91.5%),
numeric 100%, refusals 100%, qualitative 30.0% (36.7%), citations valid 90.0% (90.9%). Cost
$0.0129 per query ($0.0126), latency p50 3.8 s / p95 14.0 s (4.4 s / 15.1 s). The number of
answers that needed a repair turn is unchanged (86 vs 87): on qualitative items the sentence
rules mostly fire on answers that already had a number problem.

## Consequences

- An answer the user sees is less likely to carry an uncited sentence or a remark about the
  search, and if one survives the repair it is listed in `uncited_claims`, not hidden.
- The qualitative gain is probably real but small: +9.4 points on the mean, with the
  run-to-run swing still about 13 points. Don't quote one run.
- What fails now is mostly different. In the new baseline's 21 qualitative failures, the
  sentence has a citation but the judge says the passage doesn't support it (14 pass the
  judge's scores but fail the citation check). Four of them are still the opening sentence. A
  `read_section` tool (so "the excerpt is cut off" can be checked instead of written) and
  better opening summaries are the next things to try.
- `SEARCH_TALK` is a regex, so it will miss new phrasings. The tests pin both directions: real
  phrasings from the stored runs stay flagged, and a filing's own "cut off", "truncated" and
  "we could not" are not. An answer that is a refusal is never sent back.
- At the step limit, an answer that was sent back but never repaired is returned with
  `trace.repaired` set. That was already true for number problems; it is left as is.
