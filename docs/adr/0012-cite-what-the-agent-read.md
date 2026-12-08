# 0012. A citation covers what the agent read, and `read_section` reads on

- Status: accepted
- Date: 2026-12-08
- Part: 5

## Context

ADR 0011 stopped the agent writing "the excerpt I retrieved cuts off…", but not the reason it
wrote it. `search_filings` showed the model the first 1,500 characters of each chunk, and the
citation it registered covered the **whole chunk**:

- chunks run 2,057 / 3,639 / 4,506 characters at p10 / p50 / p90 (20,456 chunks), and 93% are
  longer than 1,500, so for a typical chunk the model saw about 40% of the text it cited;
- the judge and the reader resolve a citation's full span, so they could see text the agent
  never had. That is how the judge marked a remark false: Intel's answer said the MG&A passage
  "was cut off", and the judge found "$118 million of higher incentive-based cash compensation"
  in the cited passage. That figure starts at character 1,595 of a 3,384-character chunk, just
  past what the agent was shown;
- the same gap let an answer pass on text in the unseen part of a chunk, by luck.

Workflow excerpts (`analyst/workflows/sources.py`, tearsheets and earnings briefs) had the same
cut.

## Options

1. **Show the whole chunk.** About 2.4× the search output per call. It still stops at the chunk's
   end, so a list running into the next chunk stays cut.
2. **Narrow each citation to what is shown, and add a tool to read on.** The citation always
   matches what the agent read, and the agent pays for more text only when it asks for it.
3. **Leave the span, and tell the judge where the shown part ended.** That fixes the grade but
   not what a reader sees in a citation.

## Decision

Option 2.

- `retrieval.citation.shown()` narrows a citation to the excerpt the model is shown (cut at a
  word), with a new end, snippet and hash, so `verify()` still holds. Both `search_filings` and
  the workflows' `to_excerpt` use it.
- `read_section(ref)` returns up to 3,000 more characters after a filing excerpt's ref, in the
  same filing section (from `filing_sections`; where a section is split into several rows, as
  in 59 filings, it stops at the end of the row), as a new citable ref, and says whether the
  section continues. It refuses refs that aren't filing text. The no-search ablation drops it
  along with `search_filings`.
- The system prompt says an excerpt is the start of a passage and to call `read_section` when
  it stops too early. The ADR 0011 repair message for search talk says the same. A broader
  "never write about your search" prompt line was left out, because ADR 0009's similar rule
  broke a numeric answer.

**The numbers** (`claude-sonnet-5-5`, ADR 0010 judge, 2026-12-08):

| | Qualitative pass per run | Mean |
|---|---|---|
| ADR 0011 (before) | 43.3%, 40.0%, 40.0%, 30.0% | 38.3% |
| This change | 46.7%, 30.0%, 36.7%, 43.3% | 39.2% |

- **Pass rate:** no measurable change. Paired by question over three runs each (the ADR 0011
  runs with stored results, and this change's three qualitative runs), 8 pass more
  often, 11 less often and 11 the same (sign-flip p = 1.0). The grade is stricter now, because a
  passage counts only as far as the agent read it. So holding level means the agent now
  supports from what it read what it previously got credit for by luck.
- **Use:** the agent called `read_section` in 8, 9 and 9 of the 30 qualitative answers in the
  three qualitative runs, and in 6 in the full run.
- **Search talk:** answers with search talk were already low after ADR 0011 (3, 2 and 1 per
  run) and stay low (2, 1, 2 and 1).
- **New full baseline (224 items):** 92.0% overall (ADR 0011: 90.6%); qualitative 43.3% (30.0%;
  this run's draw, see the table); refusals 100%; citations valid 91.4% (90.0%); $0.0132 per
  question ($0.0129); latency p50 3.6 s.
- **Numeric:** 99.4% (178 of 179). The miss is Intuit's revenue growth. The agent answered the
  repair request for an uncited "13.9%" in plain text, repeating the same answer. It is flagged
  (uncited, low confidence). That path predates this change, and every earlier full run scored
  100%.
- **CI:** the smoke recording was re-recorded (new tool definitions, narrower citations; $0.25).
  It replays at the same floors: 95.0% overall, `gate passed`.

## Consequences

- A citation's span is now exactly what the agent read, so the citation panel, the judge and
  the number check all see the same text. Grades from before 2026-12-08 used the full chunk and
  are not strictly comparable. Re-judging those stored answers would not fix that, because
  their citations hold the old spans.
- An answer needing text deep in a long section costs a few more calls. The full run's cost per
  question rose 2%.
- `read_section` covers only text after a citation. If what the agent needs comes before an
  excerpt, it still has to search again.
- The pass rate did not move, so the remaining failures are not about missing text. In the new
  baseline, 16 of 17 qualitative failures have the facts right (judge correct ≥ 4). They are
  mostly cited sentences the judge says the passage doesn't support, as in ADR 0011.
