# Progress

**Current part:** none. All 6 parts done; deployed at https://footnote-vau6.onrender.com

| Part | Name | Status |
|------|------|--------|
| 1 | Financial data layer (SEC EDGAR + XBRL) | done (v0.1.0) |
| 2 | Filing search with citations (hybrid retrieval) | done (v0.2.0); check 3 waived by Maxx: hybrid 14/15 vs vector 15/15 on gold, tied 20/20 on held-out |
| 3 | The analyst agent (tools, deterministic math, cited answers) | done (v0.3.0) |
| 4 | Banker deliverables (comps → Excel, tearsheet, earnings brief) | done (v0.4.0); check 3 recalculated in LibreOffice, not Excel |
| 5 | Evals (golden set, numeric + citation graders, CI gate) | done (v0.5.0); human labels and judge fixes 2026-12-03 (ADR 0009, 0010); claim post-check and `read_section` 2026-12-08 (ADR 0011, 0012): 92.0% overall, qualitative 43.3% on the baseline run (39.2% mean over 4 runs) |
| 6 | Ship it (API, web UI, Docker, deploy, observability, demo) | done (v0.6.0); deployed on Render 2026-12-03 |

**v0.7.0 (2026-12-08):** Part 5 follow-ups: human labels, judge fixes (ADR 0009, 0010), claim post-check (ADR 0011), citations cover what the agent read + `read_section` (ADR 0012). Baseline 92.0% overall.

## Decisions
<!-- Claude Code: record judgment calls here, one line each, with the part number. -->
- 2026-12-03: Maxx dropped the demo GIF. Removed `docs/img/demo.gif`, `web/scripts/record_demo.mjs`, the GIF requirement in `docs/parts/PART-6.md` (item 7), and the large-file hook exemption.
- P1: ADR 0001: cache SEC responses forever (`--refresh` to re-fetch JSON); upserts write only changed rows.
- P1: ADR 0002: per-period candidate fallback for canonical concepts (439 vs 280 FY revenue points).
- P1: `docker compose` maps Postgres to host port **5433** (`POSTGRES_HOST_PORT`), because 5432 is taken on Maxx's machine. CI still uses its own 5432 service.
- P1: Rate limiter burst is 1, not 8. With burst 8 at 8/s the test saw 15 requests in the first second.
- P1: Only the `us-gaap` and `dei` taxonomies are ingested. `concept` is stored as `taxonomy:Name` (e.g. `us-gaap:Revenues`).
- P1: Facts whose accession isn't in the submissions listing get a stub `filings` row (form + filed date from the fact), so every fact has a filing FK. Stubs never overwrite full rows.
- P1: A filing listed under two companies (JPM's 13G on ADI) keeps the first company's `cik`/`url`, so re-runs don't flip it.
- P1: Older submissions pages are followed only until 3 10-Ks + 4 10-Qs are found (needed for GS, MS and other banks).
- P1: `SeriesPoint.fiscal_year` = calendar year of `period_end` (matches AAPL/MSFT/NVDA naming). Facts' own `fy`/`fp` belong to the reporting filing and are stored but not used for labels.
- P1: Per period, the **latest filing wins first** and tag priority only breaks ties inside one filing, so a restatement under a new tag beats the original under an old tag (review finding).
- P1: FY points are keyed by fiscal year, because GS tagged FY2008 as ending both 2008-11-28 and 2008-11-30. A year ending in the first week of January is labelled the prior year.
- P1: Instants: FY needs the fiscal year end ±7 days and Q needs a fiscal quarter end ±7 days. If the fiscal year end is unknown, instants are refused.
- P1: `shares_outstanding` uses only `us-gaap:CommonStockSharesOutstanding`. The dei cover-page count is measured weeks later and never matched a period end.
- P1: The SEC client follows redirects itself, so every hop is rate-limited and counted. `rate` must be < 10.
- P1: Tests have an autouse guard that blocks any socket connect except loopback.
- P1: Q series = discrete 80-100 day 10-Q facts, no YTD. Labelled with the company's **fiscal** year and quarter (`fiscal_period`; MSFT Jul–Sep 2025 = FY2026 Q1). Points are keyed by fiscal quarter, because NVDA tagged one year end as 01-25 and 01-27.
- P1 (Maxx asked for it after review): **Q4 is derived** in `analyst/metrics/quarters.py` as FY − (Q1+Q2+Q3), only for additive flow items, and only when Q1–Q3 tile the fiscal year. The result cites the FY fact and all three quarter facts. It is never derived for EPS or when a quarter is missing. Q4 balance-sheet values are the 10-K year-end balance (reported, not derived). Live: 1,483 derived Q4 points. MSFT FY2025 Q4 revenue = 76,441M, matching the $76.4B Microsoft reported.
- P1: CI workflows used `hashFiles()` in job-level `if:`, which GitHub rejects, so both workflows failed to parse. A gate job now checks for the file and the real job reads its output. The `pyproject.toml` gate was removed because that file now exists.
- P1: Missing line items are not derived (e.g. 5/25 companies don't tag `Liabilities`; banks have no `GrossProfit`). `get_series` returns empty for them.
- P1: XBRL values are parsed as `Decimal` (`json.loads(parse_float=Decimal)`), never float.
- P1: DB tests run in a throwaway Postgres schema per session. They skip locally if Postgres is down and fail in CI (`CI` env var).
- P1: Fixtures (`tests/fixtures/`, ~900 KB) are AAPL + MSFT, trimmed to canonical concepts since 2016. Re-record with `uv run python scripts/record_fixtures.py`.
- P2: ADR 0003: section detection = weighted heading chain (skips TOC rows and end-of-document cross-reference indexes) + bare-title fallback for key items that are pointers ("see pages 50-160").
- P2: ADR 0004: hybrid retrieval and chunk size (see the recall table below). Chunks stay at 800 tokens: 450 tied (24/25 hybrid over all 25 queries).
- P2: Each chunk carries a contextual header (`chunks.context`: company, ticker, form, filing date, section) that is full-text indexed and embedded, never cited. `PARSER_VERSION = 2` rebuilt every filing.
- P2: A 10-query held-out set (`tests/fixtures/retrieval_holdout.yaml`) was committed before the header change was measured, so it was never tuned against.
- P2: Text before the first heading is labelled `Cover` and indexed too (it has the company description in some 10-Qs). Filter it out with `sections=`.
- P2: Added a `filing_sections` table (not in the spec) so section spans are stored once per filing and the chunker's labels can be checked against them.
- P2: The "BM25" leg is Postgres full-text search, not true BM25: query lexemes OR-ed, each term scored `ts_rank × BM25 IDF` (`log(1+(N-df+0.5)/(df+0.5))`) and summed. Plain `ts_rank` with AND matched almost nothing for natural-language queries.
- P2: The token count is a regex estimate (`\w+|[^\w\s]`); real BGE WordPiece tokens are 1.08× that (p10 1.04, p90 1.13). So an "800-token" chunk is ~860 model tokens, and bge-small truncates at 512, which is why ADR 0004 compares 450-token chunks.
- P2: `sentence-transformers`/torch are in an optional `ml` extra (`uv sync --extra dev --extra ml`). Tests use a deterministic `HashEmbedder` and a fake reranker, so CI doesn't download models.
- P2: Rerank is off by default (`RERANK=false` in settings, `--rerank` on the CLI).
- P2: The vector query orders by distance alone, so Postgres can use the HNSW index (review finding: an `id` tiebreak had forced an exact scan). `hnsw.iterative_scan = strict_order` keeps filtered queries at 50 candidates. With selective filters (one company) Postgres picks an exact scan instead, which is fine at this size.
- P2: Citations carry `text_sha256` of the cited text; `verify()` checks it, so a moved `char_end` fails too (review finding).
- P2: `forms`/`sections` filters are case-insensitive (`10-k`, `item 1a`).
- P2: Tests can't fall back to the default DB engine: an autouse fixture makes `get_engine()` raise, so code under test must be handed the test session.
- P2: The spec mentions BeautifulSoup/lxml; the parser uses lxml only, so `beautifulsoup4` is not a dependency.
- P2: Test DB isolation fix: tests create their tables with `checkfirst=False` in the throwaway schema and assert every table resolves there before truncating (see Notes for Maxx: incident).
- P2: Near-duplicate collapsing (same company + section, Jaccard ≥ 0.9) was tried for `orcl-capex` and reverted: recall identical on all three sets (ADR 0004). A second held-out set (`retrieval_holdout2.yaml`) was committed first; every leg scores 10/10 on it.
- P2: WFC and USB keep Risk Factors and MD&A in Exhibit 13, which isn't downloaded. Their Item 1A/7 are detected but short. Left as-is (ADR 0003 says how to fix).
- P3: ADR 0005: hand-written tool-use loop over an `LLMClient` protocol (not the SDK tool runner or Managed Agents), answers submitted via a `submit_answer` tool, number post-check with one repair turn.
- P3: Prices: Stooq (Maxx's first choice) blocks automated downloads behind a JavaScript check. When Maxx asked for prices to be added, they came from Yahoo Finance's public chart API instead: no key, no personal data, 25 requests 0.5 s apart, raw responses kept in `data/raw/prices/`. `data/prices.csv` has 525 completed daily closes (2026-10-26 to 2026-11-23). Refresh with `uv run python scripts/fetch_prices.py`.
- P3: Market cap = latest price x latest reported share count. Checking all 25 with real prices found Citigroup's last `CommonStockSharesOutstanding` is from FY2010 (29.0B, before its 1-for-10 reverse split), which gave a $3.3T market cap. Rule: a balance-sheet input more than 400 days before the latest balance sheet is refused (C, PNC 2014, WDAY 2012). One more than 100 days old is used with an age note (NVDA, CRM, ADSK, JPM, USB tag share counts only in 10-Ks). TXN has none. A split inside the window isn't detected. `dei:EntityCommonStockSharesOutstanding` (cover page) would fill the gaps; not done.
- P3: Valuation basis: latest price x latest reported shares; debt and cash from the latest balance sheet (10-Q or 10-K); revenue and EBITDA LTM when four contiguous quarters exist (Q4 derived), else the latest fiscal year (the label says which). P/E uses latest FY diluted EPS, because quarterly EPS can't be summed. EBITDA = operating income + D&A, never mixing an LTM and an FY input.
- P3: `total_debt` is the Part 1 canonical item (LongTermDebt first), so EV may miss short-term borrowings; banks' EV and EBITDA multiples aren't meaningful and aren't special-cased.
- P3: Ratios are fractions (0.25); tools also return a `display` string ("25.0%", "$1.50B", "9.3x"), so the model can restate a value without doing arithmetic.
- P3: Post-check (rebuilt after review, ADR 0005): each number must match a typed value of the ref cited in its sentence (unit kind, written rounding, stated sign). Skipped as labels: years, FY/Q, form/Item/Note/Tier/Level names, dates, list numbering, and integers 0-12 before a count word. Claims without numbers aren't citation-checked beyond "cite something" (Part 5).
- P3: Tool calls in one turn run sequentially (one DB session each) and go back in one user message; "parallel" means the model may issue several per turn.
- P3: Model `claude-sonnet-5-5` (from `.env`), effort `medium` (`AGENT_EFFORT`), adaptive thinking (model default), cached system prompt + tools, server-side refusal fallback (`fallbacks="default"`).
- P3: Live tests (`-m live`) skip the no-network and no-default-engine test guards and only read the real DB.
- P3: After run 1 of the live check (4/5), the system prompt and the repair message were changed to say the `[^n]` marker must be in the same sentence as the number. No test or threshold changed. Run 2: 5/5; run 3 (post-check rebuilt): 5/5; run 4 (second review): 4/5, JPM flagged for a marker in the next sentence; run 5 (repair message quotes the sentences): 5/5.
- P4: ADR 0006: comps workbook = blue cited inputs + live formulas on Comps, NM by `IF(AND(ISNUMBER..), IF(den>0, ..), "NM")`, stats over peers only. Tests recalculate the workbook with the `formulas` package (LibreOffice isn't installed) and compare every cell to `analyst.metrics`.
- P4: Market cap uses the newer of the balance-sheet and cover-page (`dei:EntityCommonStockSharesOutstanding`) share counts. Companies without a market cap went from 4 (C, PNC, TXN, WDAY) to 1 (WDAY, last tagged 2018).
- P4: Comps P/E = market cap / net income (a formula). The agent's `compute pe` is price / FY diluted EPS.
- P4: Comps uses LTM revenue and net income when four contiguous quarters reach the latest FY; EBITDA's two legs share one window, which is usually the FY (quarterly D&A is rarely tagged). Bases are shown per row. Deriving LTM D&A from YTD is left for later.
- P4: Workflows hand the agent source material up front (`loop.run(context=...)`): 10-K Item 1 / 1A chunks, 10-Q MD&A chunks, computed deltas. These are registered as refs, so the post-check accepts their numbers only when cited.
- P4: Tearsheet profile on page 1, sources on page 2 (the "one page" is the profile). A per-share split warning compares the share count implied by NI / EPS across the displayed years: NVIDIA FY2022 EPS $3.85 is pre-split next to FY2023 $0.17.
- P4: Earnings risk diff: a 10-Q Item 1A paragraph (>= 80 chars) is new if no 10-K Item 1A paragraph has a difflib ratio >= 0.85. "No material changes" statements don't count as new. At most 8 new paragraphs go to the agent, and the brief says how many there were.
- P4: `.gitattributes` marks pdf/xlsx/png binary. ReportLab PDFs are plain ASCII, so `text=auto` treated them as text and line-ending conversion would break their xref offsets.
- P4: Incident (fixed): the first set of examples was generated while the Part 3 mutation script ran in the background. It edits source files in place, so the JPM summary showed a mutated EV (peer median EV/Revenue 8.7x instead of 4.3x). All examples were deleted and regenerated with nothing else running.
- P5: ADR 0007: the CI smoke eval replays a live recording on the 4-company seed corpus (hash embedder) and is gated on `evals/baseline/thresholds.json`, keyed `dataset@corpus`. Replay is deterministic, so the `smoke@seed` floors equal the recorded values (90% overall, 100% numeric, 86.67% citation valid).
- P5: The judge is the agent model (`claude-sonnet-5-5`). A qualitative item passes when judge correct >= 4 and grounded >= 4 **and** `citation_valid` passes (review finding: the judge alone passed 10 answers with judge-flagged unsupported sentences). Numeric items and refusals that state a figure need valid citations too. The summary still shows the judge-only rate next to it.
- P5: A refusal's citation check covers money, percentages and multiples only. A bare count ("not one of the 25 companies covered") is not a figure to cite; the first strict regrade failed 5 of 12 honest no-postcheck refusals on "25".
- P5: `--regrade <run dir>` re-applies the graders offline. Results now store citation objects (`citation_data`). Older runs keep their stored citation grade and `section_hit`, and get the new pass rule.
- P5: The seed corpus pins `seed_corpus/prices.csv` (the 4 tickers' rows from `data/prices.csv` at recording time, byte-identical), so refreshing prices can't break the CI replay.
- P5: Recordings store `agent_sha256` (system prompt + tool definitions); replay raises `ReplayMismatch` on any change. The judge prompt is not fingerprinted (ADR 0007).
- P5: The first live attempts (2026-11-24 and 2026-12-01) failed with "credit balance is too low". The runner stopped after the first errors and spent $0.
- P5: The first smoke recording was made against the full corpus by mistake ($0.29). It can't be replayed on the seed corpus, so it was discarded and re-recorded on a fresh `analyst_seed` DB ($0.28).
- P5: Gold-set fix: `qual-15-ORCL` said "total revenues grew 8% to about $44.5B", which is the cloud-and-license subtotal. XBRL total is $52,961M, and the agent was right. Dataset bumped `2026-11-24.1` -> `2026-12-01.1` and the full run repeated, so the baseline grades the committed set.
- P5: One judge call (`qual-28-PNC`) returned degenerate JSON (`}</br>` repeated until it broke). The judge now retries once, and a lost attempt is charged at an upper bound (prompt chars / 3 in + max_tokens out). The baseline was not re-run for it, to stay in budget: 223/224 graded.
- P5: Ablations run on a fixed 60-item stratified subset (`evals/baseline/ablation_ids.txt`: 4 numeric per template, 16 qualitative, 12 refusal, 26 tickers). The "none" row is the baseline restricted to those ids, so no fourth run was paid for.
- P5: Total live spend for Part 5 on 2026-12-01: $9.41 (Maxx's cap: $12). Breakdown: smoke $0.29 + $0.28, full $3.19 + $3.12, ablations $0.49 + $0.88 + $1.16.
- P5 (2026-12-03): ADR 0009: the judge is told which citations cover each sentence (a marker ending its line, a list's colon lead-in, or for a lead-in the list it introduces; headings and table headers make no claim). Pass/fail agreement with the 20 human labels 40% → 55% (same answers, judge-only change). Baseline qualitative 6.9% → 30.0%, overall 87.9% → 90.6%; that also includes grader fixes #2/#7 and a fresh agent run, so it isn't all the judge.
- P5 (2026-12-03): An agent prompt rule against retrieval commentary ("the excerpt cuts off") was tried and reverted: Intuit's revenue growth failed 3 of 3 with it (headline lost its marker) and passed 3 of 3 without. Not shipped.
- P5 (2026-12-03): `scripts/mutation_check_part5.py`: 36/36 caught at the time, 9 of them new for the coverage rules and `rejudge` (44/44 after ADR 0010, 8 new for the labels and `--rejudge`, including its part-reviewer fixes). The part-reviewer's findings (bold sentences treated as headings, lists inheriting across a blank line or from a non-colon sentence, docs crediting the whole baseline move to the judge) were fixed; the narrowed rules change coverage for 1 of 87 stored judged answers (vector-only ADBE).
- P5 (2026-12-03): `python -m analyst.evals.human_labels rejudge` re-scores the labeled answers with the current judge prompt (~$0.30); the first judge's scores stay under `judge_v1`.
- P5 (2026-12-03): Live spend about $9.30: rejudge 2 × ~$0.29, full runs $3.01 (reverted prompt) + $2.83, smoke recordings $0.26 + $0.25, ablations $0.49 + $0.75 + $1.03, re-asks $0.12.
- P5 (2026-12-03): ADR 0010: the judge sees each citation's label (company, form, filing date, period of report, section) and a computed value's inputs. Human-label pass/fail agreement 55% → 70%, grounded within 1 point 90% → 100%. The baseline's stored answers re-judged with `--regrade --rejudge` (new; no agent calls): qualitative 30.0% → 36.7%, overall 90.6% → 91.5%. Ablations re-judged the same way, so every row uses one judge. Part-reviewer fixes: a failed judge call keeps that item's stored result instead of losing the run, a run saved without citation objects keeps its stored scores, and summaries now record `judge_model`.
- P5 (2026-12-03): An agent prompt rule to cite the opening sentence was tried and reverted: over three runs each of the 30 qualitative items, flagged first sentences were 17 with it and 16 without; pass rates 46.7/30.0/26.7% vs 36.7/30.0/20.0% (means 34.4% vs 28.9%, within the noise; run directories listed in ADR 0010). The same agent on the same 30 questions ranges over ~17 points, so one run can't show a small qualitative gain.
- P5 (2026-12-08): ADR 0012: a search or workflow citation now covers only the excerpt the model is shown (it used to cover the whole ~3,600-char chunk while the model saw 1,500), and a `read_section` tool reads on within the section as a new ref. Qualitative mean 38.3% → 39.2% over four runs each (no measurable change under the stricter grading); `read_section` used in 8-9 of 30 qualitative answers. New baseline 92.0% overall. Live spend $7.27 (three qualitative runs $4.07, full $2.95, smoke re-recording $0.25). Mutations: Part 3 66/66 (5 new), Part 4 26/26 (1 new). Part-reviewer fixes: `read_section` reads a window instead of the whole filing text, a search hit without chunk text is dropped rather than cited whole, a section split across `filing_sections` rows ends at its first row (documented), `cut_at_word` edge cases tested. `uv sync --extra dev` alone uninstalls the `ml` extra; sync with `--extra ml` before live evals.
- P5 (2026-12-08): ADR 0011: the post-check also sends back a factual sentence no citation covers and a sentence about the search ("the excerpt I retrieved cuts off"), in the same single repair turn; coverage rules moved to `analyst/agent/coverage.py`, shared with the judge. A wording-only repair that breaks a number or changes `refused` keeps the first answer. Qualitative mean over runs 28.9% → 38.3%; answers with a flagged sentence 13-15/30 → 3-7. Live spend $6.89 (three qualitative runs $3.99, full baseline $2.90). Mutation checks: Part 3 61/61 (13 new for the sentence rules, the kept-first rule and the review fixes), Part 5 45/45 (1 new for run directories). Part-reviewer fixes: the wording-fix line no longer contradicts a number repair, a plain-text repair can't bypass kept-first, `uncited_claims` is shown in the CLI, reports and web UI and kept on `--regrade`, and search talk no longer matches a filing's own "cut off" or "we could not". The previous session had stopped mid mutation run and left the `refused` mutant in `loop._worse`; it was found by ruff (unused variables) and restored.
- P5 (2026-12-08): eval run directories get `-2`, `-3`... when the name is taken: two runs that finished in the same second wrote to one directory and one run's per-question results were lost.
- P5 (2026-12-03, ADR 0010 work): live spend about $8.60: qualitative runs 5 × ~$1.35 (the sixth comparison run is the re-judged baseline), re-judges $0.30 (labels) + $0.45 (baseline) + $0.47 (trial) + $0.39 (ablations), smoke recording $0.24.

- P6: ADR 0008: one small container; BGE on onnxruntime instead of torch (max diff 2.4e-7; 312 MiB after a question with its memory arena off, 410 with it on); API keys + per-key limits + a daily $ cap; the CI browser test runs the real image in replay mode.
- P6: Routes are at the root as the spec names them (`/ask`, `/workflows`, ...). The UI uses hash routes (`#/workflows`), so the two never clash; the built UI is served at `/` by the same app.
- P6: `/ask` is a POST that streams SSE, so the UI reads it with `fetch` + a stream reader (EventSource only does GET). A keep-alive comment goes out every 15 s for proxies.
- P6: Spans come from the agent's own trace: each model call and tool step is recorded as it finishes (`loop.run(on_event=...)`), and the API turns them into spans timed back from their end. No OpenTelemetry SDK: the spans are stored as JSON in `request_traces` ("OpenTelemetry-style" in the spec).
- P6: `/health` and `/config` aren't stored as traces (polled often); everything else under an API route is.
- P6: Downloads need the key header, so the UI fetches a file as a blob and saves it; a plain link would have to put the key in the URL.
- P6: Workflow runs are created first (`Workflow.start`) so `POST /workflows/{type}` can return the id at once; the run executes in a thread pool. Runs left queued or running by a restart are marked failed at startup.
- P6: The daily spend cap applies only when `LLM_MODE=anthropic`; replay costs nothing (its recorded costs still show, labelled).
- P6: `postgres://` / `postgresql://` URLs (Render, Heroku) are rewritten to `postgresql+psycopg://`, because only psycopg 3 is installed.
- P6: The seed's BGE vectors are float16 (0.78 MB) to stay under the repo's 1 MB file hook; top 10 results were identical to float32 on 10 of 10 queries.
- P6: Answers are markdown (bold, tables, bullets). The UI renders a small subset itself, as React text nodes (no HTML injection), with `[^n]` markers as buttons.
- P6: The `.env.example` file can't be read or edited from this session; the new variable names are listed in docs/DEPLOY.md (see Notes for Maxx).

## Acceptance results
<!-- Claude Code: paste the output of each part's acceptance checks here when done. -->

### Part 1 (2026-11-23)

**1. `docker compose up -d` then `uv run alembic upgrade head`: PASS** (fresh schema via `downgrade base` first)
```
 Container footnote-db-1 Running
INFO  [alembic.runtime.migration] Running downgrade 9c79c4d2bb5f -> , companies filings facts
INFO  [alembic.runtime.migration] Running upgrade  -> 9c79c4d2bb5f, companies filings facts
$ uv run alembic check
No new upgrade operations detected.
```

**2. `uv run pytest -q` passes; `uv run ruff check .` clean: PASS**
```
72 passed in 7.79s
All checks passed!
36 files already formatted
Success: no issues found in 19 source files   (mypy)
```
(Re-run after the review fixes: 72 passed. After adding fiscal-quarter labels and derived Q4: **92 passed**, ruff/format/mypy clean.)

**3. Live ingest of `data/universe.csv` finishes; second run makes 0 SEC requests and changes 0 rows: PASS**
```
# first live run (cold cache), after the pagination + shared-filing fixes were applied on top
25 companies | rows changed: companies=25 filings=108725 facts=823354 | documents downloaded=157 | SEC requests=203 cache hits=5
25 companies | rows changed: companies=0 filings=122297 facts=0 | documents downloaded=18 | SEC requests=78 cache hits=208
# rebuild into an empty DB from the disk cache
25 companies | rows changed: companies=25 filings=230954 facts=823354 | documents downloaded=0 | SEC requests=0 cache hits=286
# second run
25 companies | rows changed: companies=0 filings=0 facts=0 | documents downloaded=0 | SEC requests=0 cache hits=286
```
175/175 primary documents (3 10-K + 4 10-Q × 25) are in `data/raw/filings/{cik}/{accession}/`. `data/raw` totals 918 MB.

**4. `show AAPL revenue` returns ≥ 5 fiscal years, each with an accession; latest matches the 10-K: PASS**
```
AAPL  Apple Inc.  (CIK 320193)  revenue
FY    Period                            Value  Unit  Concept                                                      Form    Accession             Fact id
2007  2006-10-01..2007-09-29   24,578,000,000  USD   us-gaap:SalesRevenueNet                                      10-K/A  0001193125-10-012091  21268
...   (20 fiscal years, 2007-2026, all with accession numbers)
2016  2015-09-27..2016-09-24  215,639,000,000  USD   us-gaap:Revenues                                             10-K    0000320193-18-000145  21256
2017  2016-09-25..2017-09-30  229,234,000,000  USD   us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax  10-K    0000320193-19-000119  21136
2018  2017-10-01..2018-09-29  265,595,000,000  USD   us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax  10-K    0000320193-20-000096  21146
2019  2018-09-30..2019-09-28  260,174,000,000  USD   us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax  10-K    0000320193-21-000105  21166
2024  2023-10-01..2024-09-28  391,035,000,000  USD   us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax  10-K    0000320193-26-000026  21237
2025  2024-09-29..2025-09-27  416,161,000,000  USD   us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax  10-K    0000320193-26-000026  21249
2026  2025-09-28..2026-09-26  478,834,000,000  USD   us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax  10-K    0000320193-26-000026  21255
```
Spot check: accession `0000320193-26-000026` is Apple's 10-K filed 2026-11-03 for the period ending
2026-09-26 (`aapl-20260926.htm`, downloaded to `data/raw/filings/320193/0000320193-26-000026/`).
Its MD&A reads *"Total net sales $ 478,834 15 % $ 416,161 6 % $ 391,035"* ($ millions), which matches
478,834,000,000 for FY2026 and the two prior years. The check searched the downloaded HTML text;
it was not compared visually against the rendered page on sec.gov.

**5. README has a "Part 1" section: PASS**: see README.md → "Part 1: Financial data layer".

**Mutation checks** (`uv run python scripts/mutation_check.py`): **22/22** guarantees, each broken on purpose and caught by a failing test. The final run, after adding Q4, added 6 cases: Q4 arithmetic, the contiguity check, no-EPS, fiscal labels, the 10-K Q4 balance, and fiscal-quarter keying.
```
CAUGHT | idempotent upsert (drop IS DISTINCT FROM guard) | 2 failed
CAUGHT | instant facts unique (drop NULLS NOT DISTINCT) | 1 failed
CAUGHT | disk cache (never read cache) | 2 failed
CAUGHT | rate limit (burst = rate) | 1 failed
CAUGHT | User-Agent header (dropped) | 1 failed
CAUGHT | retry on 429/5xx (none) | 3 failed
CAUGHT | restatement de-dupe (keep oldest) | 1 failed
CAUGHT | candidate fallback order (lowest priority wins) | 1 failed
CAUGHT | client uses the rate limiter (skip acquire) | 1 failed
CAUGHT | redirects rate-limited (let httpx follow them) | 1 failed
CAUGHT | Q instants on quarter ends (accept any instant) | 1 failed
CAUGHT | one FY point per fiscal year (key by exact end date) | 1 failed
CAUGHT | FY duration filter (accept any duration) | 1 failed
CAUGHT | Q duration filter (accept YTD) | 1 failed
CAUGHT | shared filing keeps cik/url (keep nothing) | 1 failed
CAUGHT | older submission pages (never follow) | 1 failed
```
Earlier passes missed 3 mutations, and each test was fixed: the FY and Q filter tests passed because of input
order, and the shared-filing test bypassed the ingest call site.

**part-reviewer findings and what was done**
| # | Finding | Action |
|---|---|---|
| 1 | Restatement lost when the restated value is under a lower-priority tag | Fixed: the latest filing ranks first. New test and mutation. AAPL FY2017-18 now cite the 2019/2020 10-Ks (same values). |
| 2 | Q instants unfiltered; dei cover-page date showed up as a "quarter" | Fixed: Q instants must sit on a fiscal quarter end. dei fallback removed. |
| 3 | No test that the client calls the limiter | Fixed: counting-limiter test and mutation. |
| 4 | Redirect hops skipped the limiter | Fixed: redirects followed manually through the limiter. |
| 5 | First-week-of-January year ends mislabelled | Fixed: `fiscal_year_label`. |
| 6 | No fiscal year end → mid-year instants; same-end tie order-dependent | Fixed: refuse instants; deterministic rank. Also found GS duplicate FY2008 → key FY by year. |
| 7 | Shared-filing owner depends on ingest order | Accepted, documented in ADR 0001 (facts are unaffected). |
| 8 | `rate == 10` allowed | Fixed: must be < 10. |
| 9 | `show` column said "FY" in Q mode | Fixed: "Year". |
| 10 | No global network block in tests | Fixed: autouse guard plus a test for it. |
| 11 | `%` in DATABASE_URL breaks alembic configparser | Fixed: escaped. |

**FY coverage 2021+ (points per company × canonical item)**: 25/25 companies have ≥ 4 years of
revenue, net income, EPS, assets, cash and operating cash flow. The gaps are real absences in the
source data: banks don't report gross profit, operating income or (some) capex; ADI/ADSK/AMD/INTC/ORCL
don't tag `Liabilities`; C/PNC/TXN/WDAY have no FY-end `CommonStockSharesOutstanding`.

### Part 2 (2026-11-23)

**1. All Part 1 filings parsed; ≥ 95% of 10-Ks have Item 1A and Item 7 detected: PASS (100%)**
```
$ uv run python -m analyst.retrieval.index
# first run: 175/175 filings parsed, 20,456 chunks written (~70 s); embedding was killed at 13,632 (low memory)
# resumed run:
filings: 175 on disk, 0 parsed | chunks written: 0 | chunks embedded: 6824
$ psql -c "select count(embedding), count(*) from chunks"   ->   20456 | 20456
$ uv run python scripts/section_survey.py
10-K: 75 filings | risk factors + MD&A detected: 75/75 (100.0%) | both >= 2000 chars: 69/75 (92.0%) | avg 495,655 chars
10-Q: 100 filings | risk factors + MD&A detected: 87/100 (87.0%) | both >= 2000 chars: 61/100 (61.0%) | avg 273,457 chars
```
The 6 short 10-Ks are WFC × 3 and USB × 3 (Risk Factors ~250 chars, MD&A ~300 chars): their
10-K points to Exhibit 13, which is not downloaded. Most short 10-Q Part II Item 1A sections say
"no material changes" (e.g. TXN, 182 chars). Details and the earlier approach's numbers: ADR 0003.

**2. `pytest`, `ruff` clean: PASS**
```
144 passed in 28.06s
All checks passed!
58 files already formatted
Success: no issues found in 39 source files   (mypy)
No new upgrade operations detected.            (alembic check)
```

**3. Retrieval eval, recall@5: hybrid ≥ both MET on the held-out set (10/10), NOT met on the gold set (14 vs vector 15)**

Final index: 800-token chunks with contextual headers (ADR 0004 update), 20,456 chunks, HNSW.
```
$ uv run python -m analyst.retrieval.evaluate --rerank --misses
15 gold queries, recall@5
| Retriever | open (no filter) | ticker-filtered | s/query (open) |
|---|---|---|---|
| vector-only | 1.00 (15/15) | 1.00 (15/15) | 0.48 |
| full-text-only | 0.93 (14/15) | 0.93 (14/15) | 0.18 |
| hybrid (RRF) | 0.93 (14/15) | 0.93 (14/15) | 0.21 |
| hybrid + rerank | 1.00 (15/15) | 1.00 (15/15) | 7.61 |
full-text-only: open missed ['orcl-capex']; filtered missed ['orcl-capex']
hybrid (RRF): open missed ['orcl-capex']; filtered missed ['orcl-capex']

$ uv run python -m analyst.retrieval.evaluate --rerank --misses --gold tests/fixtures/retrieval_holdout.yaml
10 gold queries, recall@5
| Retriever | open (no filter) | ticker-filtered | s/query (open) |
|---|---|---|---|
| vector-only | 1.00 (10/10) | 1.00 (10/10) | 1.18 |
| full-text-only | 0.80 (8/10) | 0.80 (8/10) | 0.32 |
| hybrid (RRF) | 1.00 (10/10) | 1.00 (10/10) | 0.37 |
| hybrid + rerank | 1.00 (10/10) | 1.00 (10/10) | 11.70 |
full-text-only: open missed ['intu-seasonality', 'adi-industrial']; filtered missed ['intu-seasonality', 'adi-industrial']
```
(Held-out timings are higher because that run overlapped the 450-token embedding job.)

Second held-out set (`retrieval_holdout2.yaml`, 10 queries, committed before measuring any fix), 2026-11-24:
```
| vector-only | 1.00 (10/10) | 1.00 (10/10) | 3.57 |
| full-text-only | 1.00 (10/10) | 1.00 (10/10) | 0.18 |
| hybrid (RRF) | 1.00 (10/10) | 1.00 (10/10) | 0.16 |
| hybrid + rerank | 1.00 (10/10) | 1.00 (10/10) | 8.10 |
```
Across both held-out sets (20 queries): hybrid 20/20, vector 20/20, full-text 18/20. Near-duplicate
collapsing was tried against `orcl-capex` and changed no number on any set, so it was reverted (ADR 0004).

"full-text-only" is the spec's "BM25-only" leg: Postgres full-text with OR-ed terms and BM25 IDF
weights, not true BM25 (ADR 0004). Hybrid's gold miss is `orcl-capex`: the full-text leg ranks the
first gold-section chunk 15th, and Item 1 / Item 8 cash-flow chunks that sit mid-list in both legs win
the fusion (first Item 7 chunk at rank 14). I did not tune RRF, weights or labels to close it.

History: before headers, gold was vector 14/14, full-text 13/14, hybrid 13/14 (open/filtered); the
held-out set (written first) was vector 9/10, full-text 7/8, hybrid 8/8. Headers fixed `txn-300mm`.

Chunk size, 450 vs 800 (450-token index in `analyst_exp`, also with headers), open / filtered:
```
450 gold:     vector 15/15, full-text 14/14, hybrid 15/15, rerank 15/15
450 held-out: vector 10/10, full-text 9/10,  hybrid 9/10 (miss now-subscription, open), rerank 10/10
all 25:  800 hybrid 24/24  |  450 hybrid 24/25   -> tie; kept 800 (the spec's size)
```

**4. README "Part 2" section: PASS**: README.md → "Part 2: Filing search with citations".

Before the review fixes, with an exact scan instead of HNSW, vector-only took 1.54 s/query and hybrid + rerank 9.48 s/query (same recall).

**Mutation checks** (`uv run python scripts/mutation_check_part2.py`): **37/37** caught (30 before the review, 5 added for its findings, 2 for the chunk header).
```
CAUGHT | TOC lines skipped (keep page-numbered lines) | 1 failed, 1 passed
CAUGHT | last real heading wins (no weight for real sections) | 1 failed, 2 passed
CAUGHT | ties go to later headings (prefer earlier) | 1 failed, 3 passed
CAUGHT | prose mentions are not headings (accept any 'Item N') | 1 failed
CAUGHT | title fallback for pointer items (off) | 1 failed
CAUGHT | financial statements start at first auditor report (take last) | 1 failed
CAUGHT | running headers/footers removed (never) | 2 failed
CAUGHT | ix:header dropped (keep it) | 1 failed
CAUGHT | display:none dropped (keep it) | 1 failed
CAUGHT | tables as pipe rows (join cells with a space) | 1 failed
CAUGHT | chunks never cross sections (run 500 chars past the end) | 1 failed
CAUGHT | spans round-trip (text one char longer) | 1 failed
CAUGHT | chunk size cap (2x) | 1 failed
CAUGHT | chunks overlap (no overlap) | 1 failed
CAUGHT | RRF formula (rank from 0) | 1 failed
CAUGHT | RRF counts a duplicate once (count every time) | 1 failed
CAUGHT | cik filter (ignored) | 3 failed
CAUGHT | form filter (ignored) | 3 failed
CAUGHT | section filter (ignored) | 3 failed
CAUGHT | since filter (ignored) | 3 failed
CAUGHT | full-text OR-s query terms (AND) | 1 failed
CAUGHT | full-text IDF weighting (none) | 1 failed, 1 passed
CAUGHT | rerank off by default (always on) | 1 failed
CAUGHT | vector leg can use HNSW (add an id tiebreak to ORDER BY) | 1 failed
CAUGHT | ticker and cik must agree (ignore cik) | 1 failed
CAUGHT | form filter ignores case (exact match) | 1 failed
CAUGHT | chunk header in the full-text index (text only) | 1 failed
CAUGHT | chunk header embedded (text only) | 1 failed
CAUGHT | idempotent index (always reparse) | 1 failed
CAUGHT | reparse on changed HTML (never) | 1 failed
CAUGHT | only embed pending chunks (re-embed all) | 1 failed
CAUGHT | resolve returns the exact span (off by one) | 1 failed
CAUGHT | verify checks the text (always true) | 1 failed
CAUGHT | verify checks the exact span (snippet prefix only) | 1 failed
CAUGHT | resolve rejects spans past the end (accept) | 1 failed
CAUGHT | tests never touch the real tables (checkfirst=True) | 1 error
CAUGHT | tests can't reach the real DB via the default engine (guard off) | 1 failed
```
The first full run missed 3 (TOC filter, tie-to-later, IDF). Each now has a test that targets it:
the end-of-document cross-reference index, equal-weight chains, and 8 "company" chunks vs one rare-term chunk.

**part-reviewer findings and what was done**
| # | Finding | Action |
|---|---|---|
| 1 | Status lines said "done" though check 3 isn't fully met | Fixed: status, README and CHANGELOG say exactly where it's met (now: held-out yes, gold no). Maxx decides whether that's enough to tag. |
| 2 | `verify()` accepted a citation whose `char_end` was moved inside the document | Fixed: `Citation.text_sha256`, checked by `verify()`. New test and mutation. |
| 3 | The `id` tiebreak in ORDER BY stopped Postgres using HNSW (EXPLAIN: seq scan + sort); docs claimed HNSW | Fixed: order by distance only. EXPLAIN now shows `Index Scan using ix_chunks_embedding_hnsw`. Test asserts the plan; mutation added. Eval re-run: same recall. |
| 4 | Code under test could fall back to the default engine (real DB) | Fixed: autouse fixture makes `get_engine()` raise. Test and mutation. |
| 5 | README said 75/75 without the 92% substantive figure | Fixed. |
| 6 | Hyphenated compound lexemes (`data-cent`) re-parsed into a phrase | Checked: the old phrase form matched the same rows (`third-parti`: 2,545 both ways), and `data-cent` really has df 0. Switched to a direct `::tsquery` cast anyway (simpler, exact lexeme). |
| 7 | ticker + conflicting cik → `[]` untested | Fixed: test and mutation. |
| 8 | Filters case-sensitive (`--form 10-k` found nothing) | Fixed: case-insensitive forms and sections. Test and mutation. |
| 9 | Reranker also truncates at 512 tokens; `score` becomes the cross-encoder logit | Documented in `search.py` and ADR 0004. |
| 10 | `beautifulsoup4` unused | Removed. |
| 11 | Stale "tag v0.1.0" note | Removed. |

### Part 3 (2026-11-24)

**1. `pytest`, `ruff` clean; metrics coverage 100%: PASS**
```
$ uv run pytest -q --cov=analyst/metrics --cov-report=term
analyst\metrics\computed.py      40      0   100%
analyst\metrics\finance.py       92      0   100%
analyst\metrics\prices.py        42      0   100%
analyst\metrics\quarters.py      64      0   100%
analyst\metrics\stats.py         35      0   100%
analyst\metrics\yahoo.py         42      0   100%
TOTAL                           315      0   100%
257 passed, 8 deselected
All checks passed!                     (ruff)
80 files already formatted             (ruff format)
Success: no issues found in 58 source files   (mypy)
No new upgrade operations detected.    (alembic check)
```

**2. Live: 5 sample questions in `docs/sample_questions.md` answered with citations: PASS (run 5, 5/5)**

`uv run pytest -m live tests/test_agent_live.py -s` asserts that each answer is not a refusal, has
citations, has no unverified, uncited or miscited numbers, and that every filing citation still
`verify()`s against its stored text. There were five runs:

| Run | What changed before it | Samples | Notes |
|---|---|---|---|
| 1 | first version | 4/5 | NVIDIA: a marker sat in the next sentence |
| 2 | marker wording in the prompt and repair message | 5/5 | |
| 3 | post-check rebuilt (review 1) | 5/5 | |
| 4 | review 2 fixes | 4/5 | JPM sentence flagged (correctly) and left at low confidence; the test also crashed printing a "−" |
| 5 | repair message quotes the flagged sentences; console-safe print | **5/5** | this is the run reported below |

```
8 passed in 56.56s   (5 samples + 2 refusals + doc check)
```
Whether a run passes is stochastic. When the model ignores the repair, the answer comes back
flagged, which is the designed outcome. Trimmed run 5 outputs (answer text, a few sources,
trace line; full output in `evals/results/part3_live.md`):

> **Q1. How did NVIDIA's operating margin trend over the last three fiscal years, and what did management attribute the change to?**
>
> | Fiscal year | Operating income | Revenue | Operating margin |
> |---|---|---|---|
> | FY2024 | $32.97B [^1] | $60.92B [^2] | 54.1% [^3] |
> | FY2025 | $81.45B [^4] | $130.50B [^5] | 62.4% [^6] |
> | FY2026 | $130.39B [^7] | $215.94B [^8] | 60.4% [^9] |
>
> FY2024: Gross margin rose to 72.7% from 56.9% [^10]. Management cited Data Center revenue growth of 217% and lower net inventory provisions as a percentage of revenue [^10]. FY2025: Gross margin increased on a higher mix of Data Center revenue. Operating expenses rose 45% … [^11]. FY2026: Gross margin decreased as the business moved from Hopper HGX systems to Blackwell full-scale datacenter solutions. A $4.5B charge for H20 excess inventory and purchase obligations also weighed on it [^12]. …
>
> `[^3] NVDA operating_margin FY2024 = 0.5412166377 ratio; NVDA operating_income FY2024 / revenue; from us-gaap:OperatingIncomeLoss 2023-01-30..2024-01-28 [0001045810-26-000021], us-gaap:Revenues …`
> `Trace: 8 tool calls over 5 model calls | tokens in 15,646 (+14,920 cached) out 1,830 | cost $0.0511 | 21.5 s | confidence high | repaired`

> **Q2. What was Microsoft's revenue growth in its latest fiscal year, and what does the MD&A say drove it?**
> Microsoft's revenue grew 17.8% in fiscal 2026, to $331.84B from $281.72B in fiscal 2025 [^1]. The MD&A in the 10-K filed 2026-07-29 says revenue rose $50.1 billion, or 18%, "driven by growth in Microsoft Cloud." [^2] … Intelligent Cloud: revenue increased, driven by Azure [^2]. … Foreign currency had a favorable 2% impact on revenue [^2].
> `Trace: 4 tool calls over 3 model calls | cost $0.0158 | 6.0 s | confidence high`

> **Q3. Compare the latest fiscal-year operating margins of Apple, Microsoft and Oracle, and give the peer median.**
> Microsoft 46.8% [^1], Apple 33.0% [^2], Oracle 30.6% [^3]. The median of the three is 33.0%, which is Apple's margin [^4]. The mean is 36.8% [^5].
> `Trace: 5 tool calls over 3 model calls | cost $0.0112 | 3.9 s | confidence high`

> **Q4. What does JPMorgan's latest 10-K say about interest rate risk, and what was its net income in the last two fiscal years?**
> It measures structural interest rate risk mainly through "earnings-at-risk" … [^1]. The 10-K's sensitivity table (in billions, 2025 vs 2024) shows a +100 bps parallel shift at $2.1 vs $2.3, and a -100 bps shift at (2.4) vs (2.5) [^2]. The same table shows a +200 bps shift at 3.7 vs 4.6, and a -200 bps shift at (6.0) vs (4.9) [^2]. Net income: FY2024 $58.47B [^3]; FY2025 $57.05B [^4].
> `Trace: 5 tool calls over 4 model calls | cost $0.0325 | 9.7 s | confidence high | repaired`

> **Q5. What was Intel's revenue CAGR over the last three fiscal years, and did it report a net loss in any of them?**
> Intel's revenue CAGR from FY2022 to FY2025 was -5.7% [^1]. Revenue fell from $63.05B in FY2022 [^2] to $52.85B in FY2025 [^3]. … FY2024: net loss of $18.76B [^5]. FY2025: net loss of $267.0M [^6].
> `Trace: 5 tool calls over 4 model calls | cost $0.0171 | 5.7 s | confidence high | repaired`

Hand checks: NVDA FY2024 32,972 / 60,922 = 54.1%; INTC (52.85 / 63.05)^(1/3) − 1 = −5.7%; MSFT 331.84 / 281.72 − 1 = 17.8%.
Cost of the 7 live questions per run: $0.166, $0.156, $0.150, ~$0.16, $0.140; about $0.77 in total.
Run 5 median latency was 5.7 s. The first `search_filings` in a process loads the embedding model.

**3. A company not in the universe, or a fact not in the filings, gets a refusal: PASS (runs 1-5)**

> **R1. What was Tesla's revenue in fiscal 2025?** Tesla is not in the covered universe, so its fiscal 2025 revenue is not in the filings I can access. I can't answer this one. `REFUSED`
>
> **R2. What was Goldman Sachs's gross profit in its latest fiscal year?** Gross profit is not in the filings. Goldman Sachs reports no gross profit line in its XBRL data, which is typical for a bank. The closest reported figure is net revenues (revenues net of interest expense) of $58.28B for FY2025 [^1]. That is not a gross profit measure. `REFUSED`

The same behaviour is tested offline with the scripted fake (`test_refusal_for_company_outside_universe`,
`test_get_financials_missing_item_says_not_in_filings`, `test_compute_refuses_negative_pe_and_missing_price`).

**4. README "Part 3" section with an architecture diagram (Mermaid): PASS**: README.md → "Part 3: The analyst agent".

**Mutation checks** (`uv run python scripts/mutation_check_part3.py`): **48/48** caught. The 2 newest are the stale-balance refusal and its age note.
- **History:** the first version had 27, all caught. Review 1 added 13 and review 2 added 6.
- **Weak tests found and fixed:** ratio-to-percent was masked by `display`; the EBITDA-window test
  never built two LTM windows; the false-"below" comparison case was missing.
- **Script fix:** it fails if a mutation's tests don't run (a renamed test once counted as "caught").
```
CAUGHT | growth refuses a zero base (only negatives refused) | 1 failed
CAUGHT | CAGR formula (drop the 1/years root) | 1 failed
CAUGHT | LTM needs contiguous quarters (skip the gap check) | 1 failed
CAUGHT | EV = mkt cap + debt - cash (add cash) | 1 failed
CAUGHT | P/E is None for negative earnings (no guard) | 1 failed
CAUGHT | quartiles interpolate like QUARTILE.INC (take lower rank) | 1 failed
CAUGHT | peer stats name the excluded peers (silent) | 1 failed
CAUGHT | Computed lineage lists its facts (empty) | 2 failed
CAUGHT | bad price rows raise (skip them) | 1 failed
CAUGHT | invented numbers are caught (everything matches) | 6 failed
CAUGHT | rounding tolerance is half a unit (10x looser) | 1 failed
CAUGHT | a ratio is a percentage (no x100) | 1 failed
CAUGHT | numbers must be cited (every sentence counts as cited) | 2 failed
CAUGHT | unknown [^ref] markers are flagged (ignored) | 1 failed
CAUGHT | labels (years, forms) are not numbers (no label stripping) | 1 failed
CAUGHT | tool values are typed: ids, dates, accessions don't count (raw digits count) | 4 failed, 1 passed
CAUGHT | units must agree (any kind matches) | 1 failed
CAUGHT | a number must be in the cited ref (any ref will do) | 1 failed
CAUGHT | sign must agree (ignored) | 1 failed
CAUGHT | question numbers only as a comparison (always fine) | 1 failed
CAUGHT | small integers skipped only before a count word (always skipped) | 1 failed
CAUGHT | a non-refused answer must cite something (no check) | 1 failed
CAUGHT | a loss written as a plain level fails (unsigned negatives pass) | 5 failed
CAUGHT | dollars and shares do not mix (any amount matches) | 1 failed
CAUGHT | an echoed question number needs a true comparison (any comparison word) | 1 failed
CAUGHT | list numbering is not a number (checked) | 1 failed
CAUGHT | filing numbers keep a stated direction (unsigned) | 1 failed
CAUGHT | exactly one repair turn (repair forever) | 1 failed
CAUGHT | a flagged answer is never 'high' confidence (keep the model's) | 1 failed
CAUGHT | at most 10 steps (15) | 1 failed
CAUGHT | the repair turn counts toward the 10 steps (one extra) | 1 failed
CAUGHT | unexpected tool exceptions go back as errors (crash the run) | 1 failed
CAUGHT | refs reset per run (keep old ones) | 1 failed
CAUGHT | parallel tool results go back in one message (one message each) | 1 failed
CAUGHT | tool errors are reported as errors (as success) | 1 failed
CAUGHT | citations renumbered in order of appearance (keep tool refs) | 1 failed
CAUGHT | model refusal stops the run (ignored) | 1 failed
CAUGHT | companies outside the universe aren't matched (any fuzzy match) | 1 failed
CAUGHT | tools refuse tickers outside the universe (no check) | 1 failed
CAUGHT | derived Q4 cites all four facts (FY only) | 1 failed
CAUGHT | compute reports a missing price (silently) | 1 failed
CAUGHT | EBITDA legs share one LTM window (any two LTMs) | 1 failed
CAUGHT | LTM is not older than the latest fiscal year (any LTM) | 1 failed
CAUGHT | balance-sheet inputs from different dates are noted (silent) | 1 failed
CAUGHT | balance-date notes only for inputs the metric uses (all three) | 1 failed
CAUGHT | cost is per million tokens (per thousand) | 1 failed
```

**part-reviewer findings and what was done**
| # | Finding | Action |
|---|---|---|
| 1 | Post-check took every digit run in tool JSON (dates, accessions, ref ids) as verified, so "grew 31%" passed once a Dec-31 date was in the trace | **Fixed.** Rebuilt: typed values only (`value`/`display`/`inputs` of ref'd items, excerpt text), unit-aware, matched against the ref cited in the same sentence. Realistic-trace tests and a mutation that restores raw digits. |
| 2 | Tests used tool output with no dates or accessions, which hid #1 | **Fixed.** Post-check tests use realistic outputs. Agent test: `get_financials` + `compute`, then an invented "31%". |
| 3 | ADR and README overclaimed ("can't be fooled", "max 10 steps") | **Fixed.** Both rewritten with the actual rules and limits. |
| 4 | Sign never checked | **Fixed.** A minus, parentheses, or "grew"/"fell" right before the number must agree with the tool value's sign. Filing-text numbers have no sign (documented). |
| 5 | Bare 0-12 integers always skipped ("P/E is 9") | **Fixed.** Skipped only before a count word ("3 years"). |
| 6 | A number from the question counted as verified ("Yes, revenue was $200B") | **Fixed in review 2** (review 1's fix still passed "$52.85B [^3], and it exceeded $200 billion"). Allowed only with a comparison word, and Python checks the comparison against the verified number. |
| 7 | Citation not checked to contain the number | **Fixed.** The number must be in a cited ref's values, otherwise it is `miscited_numbers`. |
| 8 | Claims without numbers aren't checked; `refused` is the model's call | **Partly fixed.** A non-refused answer that cites nothing is flagged. Claim-level checks are left to Part 5 (ADR 0005). |
| 9 | EBITDA could mix two LTM windows; a stale LTM could beat a newer FY | **Fixed.** The basis names its window ("LTM to 2025-12-31"), and the legs must match. LTM is used only if it is not older than the latest FY. Tests and mutations for both. |
| 10 | EV balance-sheet inputs from different dates, with no note | **Fixed.** Noted ("cash at 2026-03-31, …"). Test and mutation. |
| 11 | `fiscal_year` silently ignored for market metrics; "FY None" label | **Fixed.** Note "fiscal_year … ignored"; label "no diluted EPS reported". |
| 12 | Repair turn allowed an 11th model call | **Fixed.** The repair counts toward the 10 steps. Test and mutation. |
| 13 | Sentence split let a later clause's marker cover a number | **Fixed.** Also splits after `;` and before digits or lowercase words. |
| 14 | Unscaled numbers matched any scale | **Fixed.** By typed matching: "1.52" no longer matches $1.52B. |
| 15 | `ToolBox.refs` not reset per run | **Fixed.** Cleared at the start of each run. Test and mutation. |
| 16 | Non-`ToolError` exceptions crashed the run | **Fixed.** Returned to the model as an error result. Test and mutation. |

Second review, after the fixes above:
| # | Finding | Action |
|---|---|---|
| R2-1 | A negative value written without a minus passed ("net income was $18.76B" for a loss; "grew at a CAGR of 5.7%" for −5.7%) | **Fixed.** Needs a loss, decline or "negative" word in its sentence. Tests and mutation. |
| R2-2 | "Amount" mixed dollars and shares ("$4.37 billion" matched 4,370M shares) | **Fixed.** Dollars match only USD values, "shares" only share counts. Tests and mutation. |
| R2-3 | Question echo passed with any verified number in the sentence | **Fixed.** Needs a comparison word, and the comparison must be true. Tests and mutation. |
| R2-4 | Numbered Markdown lists always failed ("1." checked as a number) | **Fixed.** List numbering is blanked before sentence splitting. Test and mutation. |
| R2-5 | Filing-excerpt numbers lost their stated direction ("fell 41%" passed for "up 41%") | **Fixed.** Signed where the filing states a direction. Any number in the cited excerpt can still match (documented). |
| R2-6 | ADR said "same unit and agreeing sign"; PROGRESS row 6 said fixed | **Fixed.** ADR reworded, row 6 updated. |
| R2-7 | Balance-date note mentioned inputs a metric doesn't use | **Fixed.** Per metric (market cap: shares; net debt: debt and cash). Test and mutation. |

Live run 4 also crashed printing a "−" to the Windows console (cp1252). The same would have
happened in `python -m analyst.agent.ask`. Fixed with `safe_print`, and tested.

### Part 4 (2026-11-24)

**1. `pytest`, `ruff` clean: PASS**
```
$ uv run pytest -q --cov=analyst/metrics --cov-report=term
analyst\metrics\finance.py      100      0   100%
analyst\metrics\yahoo.py         42      0   100%
TOTAL                           323      0   100%       (metrics coverage still 100%)
293 passed, 8 deselected
All checks passed!                     (ruff)
97 files already formatted             (ruff format)
Success: no issues found in 73 source files   (mypy)
No new upgrade operations detected.    (alembic check)
```
New tests:
- `tests/test_comps.py` (9). The workbook has three sheets of formulas. It is recalculated with
  `formulas` and every cell equals `analyst.metrics`. Also covered: the NM rule for missing inputs
  and for negative earnings, peer stats that exclude the target and NM peers, peer override,
  unknown tickers, and the stored run.
- `tests/test_workflows_docs.py` (11). Tearsheet and earnings brief with a scripted fake LLM.
  Their citations resolve, a flagged number is labelled, the split warning and the risk diff work,
  and "no material changes" makes no model call.
- `tests/test_agent.py` (+5): cover-page shares.

**2. Live: comps for 3 targets (one per peer group), a tearsheet and an earnings brief, committed to `examples/`: PASS**
```
$ uv run python -m analyst.workflows run comps --ticker MSFT --out examples
MSFT: EV/Revenue 10.6x vs peer median 6.1x; EV/EBITDA 18.2x vs peer median 18.0x; P/E 25.6x vs peer median 18.2x
$ ... comps --ticker NVDA
NVDA: EV/Revenue 13.2x vs peer median 13.3x; EV/EBITDA 29.9x vs peer median 40.0x; P/E 20.6x vs peer median 38.3x
$ ... comps --ticker JPM
JPM: EV/Revenue NM vs peer median 4.3x; EV/EBITDA NM vs peer median NM; P/E 12.7x vs peer median 10.7x
$ ... tearsheet --ticker NVDA
NVDA tearsheet: fits on one page, sources after it     | cost $0.0558
$ ... earnings --ticker MSFT
MSFT FY2027 Q1: revenue +18.8% vs FY2026 Q1; risk factors changed     | cost $0.0523
```
Recalculating the three workbooks with `formulas` gives no errors:

| Workbook | Formulas | NM cells | Errors | Cited inputs |
|---|---|---|---|---|
| comps_MSFT | 87 | 5 | none | 71 |
| comps_NVDA | 79 | 1 | none | 64 |
| comps_JPM | 79 | 24 | none | 46 |

JPM is NM-heavy for an honest reason: banks have no operating income, and JPM and USB have no
recent `LongTermDebt` tag (latest 2014 and 2023), so EV is NM for them. P/E works for every bank.

Neither the tearsheet nor the brief has any `_Number check` flag. Hand checks:
- NVDA FY2024 operating margin 32,972 / 60,922 = 54.1%.
- MSFT FY2027 Q1 revenue 92,279 / 77,673 − 1 = 18.8%.
- MSFT net margin change 36,629 / 92,279 − 27,747 / 77,673 = 39.7% − 35.7% = +4.0 pp.

The tearsheet profile fits on page 1 (rendered with `uv run --with pypdfium2` and inspected:
`docs/img/tearsheet_NVDA_page1.png`). Its split warning reads "changes 10.1x from FY2022 to FY2023".

Examples were regenerated after the review fixes (with nothing else running). The MSFT brief's
risk diff now reports 18 new paragraphs; it was 24, and 6 of those were pieces of 10-K paragraphs.

**3. Open one comps sheet in Excel: PARTLY MET (recalculated in LibreOffice, not Excel).**
Excel desktop isn't installed on Maxx's machine (Excel COM: "Class not registered"). At Maxx's
request the three workbooks were recalculated headless in LibreOffice Calc 7 (a throwaway
`debian:bookworm-slim` container with `libreoffice-calc-nogui`), and every sheet was exported to CSV:
```
comps_MSFT: LibreOffice errors none | 45 multiple/stat cells compared with the Python recalculation, mismatches none
comps_NVDA: LibreOffice errors none | 42 compared, mismatches none
comps_JPM:  LibreOffice errors none | 42 compared, mismatches none
MSFT peer stats (EV/Rev, EV/EBITDA, P/E): median 6.1x / 18.0x / 18.2x; 25th pct 3.8x / 14.0x / 15.5x;
  75th pct 6.5x / 29.5x / 35.4x; n 7 / 7 / 7
JPM EV/EBITDA stats: NM (no bank has operating income), n 0
```
LibreOffice is an independent engine: no `#NAME?`, `#REF!` or `#DIV/0!`, and the `QUARTILE` rows
compute. Real Excel is still unchecked (for example, Excel for the web).

**4. README "Part 4" section with screenshot placeholders: PASS**: README.md → "Part 4: Banker
deliverables". It has an Excel screenshot placeholder for Maxx and the real tearsheet page image.

**Mutation checks** (`uv run python scripts/mutation_check_part4.py`): **25/25** caught
(18 at first, 7 added for the review's findings).
The Part 3 script still catches 48/48 after its two now-ambiguous targets were made unique.
```
CAUGHT | EV formula = market cap + debt - cash (adds cash) | 1 failed
CAUGHT | NM rule: no multiple on a non-positive denominator (P/E of a loss) | 1 failed
CAUGHT | NM rule: missing inputs give NM, not an error (no ISNUMBER guard) | 1 failed
CAUGHT | peer stats exclude the target (include it) | 1 failed
CAUGHT | every input carries its citation comment (none) | 1 failed
CAUGHT | inputs are blue (black) | 1 failed
CAUGHT | peer override is used (ignored) | 1 failed
CAUGHT | check values follow the formulas (EBITDA = OI - D&A) | 1 failed
CAUGHT | the run's final status is stored (stays 'running') | 1 failed
CAUGHT | workflow source material is citable (not in the post-check's outputs) | 1 failed
CAUGHT | a newer cover-page share count is used (always the balance-sheet count) | 1 failed
CAUGHT | split warning on mixed per-share bases (never) | 1 failed
CAUGHT | a flagged agent section says so (silent) | 1 failed
CAUGHT | adjacent footnote markers stay separate in the PDF (run together) | 1 failed
CAUGHT | compare with the same quarter a year earlier (same year) | 1 failed
CAUGHT | margin change = current - prior (reversed) | 1 failed
CAUGHT | near-copies of 10-K paragraphs are not new (everything is new) | 1 failed
CAUGHT | 'no material changes' means unchanged (counted as a new risk) | 1 failed
```

**part-reviewer findings (Part 4) and what was done**
| # | Finding | Action |
|---|---|---|
| 1 | `QUARTILE.INC` written without Excel's `_xlfn.` prefix: real Excel would most likely show `#NAME?`, and `IFERROR` would hide it as "NM" | **Fixed.** Legacy `QUARTILE` (identical in Excel). A test checks every workbook function is in openpyxl's plain-Excel list. Mutation added. |
| 2 | Risk diff counted pieces of 10-K paragraphs (10-Q text cut at page breaks) as new; the MSFT brief had 6 such, one backing a false "what changed" bullet | **Fixed.** A paragraph found anywhere in the 10-K text is not new. Test and mutation. MSFT: 24 → 18 new. |
| 3 | No revenue fact in the latest 10-Q → fell back to an older quarter (Citigroup: FY2025 Q4 while citing a Q3-2026 10-Q) | **Fixed.** The quarter comes from the 10-Q's own revenue point, else its period of report, else refuse. Tests and mutation. |
| 4 | Revenue LTM vs EBITDA FY mixing was shown only on Inputs | **Fixed (disclosed).** Each such row gets a "bases differ: …" note in the Comps Notes column. Test and mutation. LTM D&A from YTD is still to do. |
| 5 | Duplicate peers counted twice | **Fixed.** De-duplicated. Test and mutation. |
| 6 | Earnings table footnotes lacked concept, period and fact id; margin rows had no facts | **Fixed.** Every row cites each fact (concept, period, value, unit, form, accession, fact id). Test and mutation. |
| 7 | Tearsheet valuation footnote didn't cite the denominators | **Fixed.** Every input with its basis and facts, plus the formulas. Test. |
| 8 | A 10-K/A without Item 1/1A could be "the latest 10-K" | **Fixed.** Filings are chosen by the section needed (`latest_filing_with_section`). |
| 9 | "The 10-Q has no Part II, Item 1A" stated as fact when it may be a parse miss | **Fixed.** Now "no … section was found … (it may be missing or the parser may have missed its heading)". |
| 10 | Failed runs could stay `running` or lose cost | **Fixed.** The run is stored in `finally` with status and all agent cost so far. Test (stored as `failed`) and mutation. |
| 11 | Error message mentioned a `--no-agent` flag that doesn't exist | **Fixed.** |
| 12 | Excel market cap had no >0 guard (Python did) | **Fixed.** `IF(AND(p>0,sh>0),…)`. |
| 13 | Tearsheet footnotes not in reading order | **Fixed.** Business, financials, risks, valuation. |
| 14 | Model meta-comment in the business section ("the excerpts do not name…") | **Fixed.** The prompt allows `search_filings` on Item 1 and says to leave out what isn't there. The NVDA business section now names both segments, cited. |

Also found after the review: in the regenerated MSFT brief, the model put `[^n]` markers after the
full stop ("…25%. [^9]"), and the post-check read them as a new sentence (every number flagged).
**Fixed.** Markers right after a sentence's full stop belong to it. Test and mutation; the brief was regenerated with no flags.

### Part 5 (2026-12-01)

**1. Full eval run completed live; `summary.md` committed under `evals/baseline/`: PASS**

Live run (`uv run python -m analyst.evals.run --dataset all --concurrency 4 --budget 4`, $3.12).
It was then regraded offline (`--regrade`) under the stricter pass rule from the review:
```
# Eval summary: all on the full corpus (dataset 2026-12-01.1, ablation none, model claude-sonnet-5-5)
223 graded, 0 skipped, 1 errors, of 224 items.
| **Overall accuracy** | **87.9%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 100.0% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 6.9% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.59 / 4.72 / 3.48 |
| Expected section cited (qualitative) | 100.0% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 87.0% |
| Citations that resolve | 100.0% |
| Latency p50 / p95 | 3.63 s / 13.58 s |
| Cost per query / total | $0.0140 / $3.1220 |
```
- **Before the regrade** (judge-only qualitative pass): 92.4% overall, qualitative 41.4% (12/29).
  10 of those 12 failed `citation_valid`.
- **The error:** the PNC judge's malformed JSON (see Decisions; now retried and tested).
- **First full run** (dataset `.1`, before the ORCL gold fix): 91.1% overall, judge-only
  qualitative 33.3%, $3.19.
- **Numeric hand check:** 10 answers spot-checked by hand across 7 of the 8 templates (not
  `fy_revenue`), and every grade was right. Examples:
  - ADBE Q2 $6.62B vs 6,618M;
  - AAPL growth 2.0% vs 0.0202;
  - AAPL EV/Revenue 10.7x vs 10.68.

Ablations: 60-item subset, all four runs regraded under the strict rule (`scripts/ablation_table.py`):
| Ablation | Overall | Numeric | Qualitative pass | Judge-only pass | Expected section cited | Refusal recall | Refusal precision | Citation valid | p50 latency | $/query | graded |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 75.0% | 100.0% | 6.2% | 43.8% | 100.0% | 100.0% | 100.0% | 68.8% | 3.99 s | $0.0188 | 60/60 |
| no-search | 73.3% | 100.0% | 0.0% | 0.0% | 0.0% | 100.0% | 44.4% | 97.0% | 3.59 s | $0.0081 | 60/60 |
| no-postcheck | 63.3% | 81.2% | 0.0% | 37.5% | 100.0% | 100.0% | 100.0% | 54.2% | 3.49 s | $0.0146 | 60/60 |
| vector-only | 73.3% | 100.0% | 0.0% | 50.0% | 93.8% | 100.0% | 100.0% | 66.7% | 3.99 s | $0.0193 | 60/60 |

The 6 no-postcheck numeric failures all have the right number (`numeric_match` passed). Each has
an uncited headline, e.g. AAPL "33.0%" with the marker one sentence later.

Smoke eval (seed corpus): recorded live, stamped with the agent fingerprint, then replayed
offline with an invalid key, after all the review fixes:
```
# Eval summary: smoke on the seed corpus (dataset 2026-12-01.1, ablation none, model claude-sonnet-5-5)
20 graded, 0 skipped, 0 errors, of 20 items.
| **Overall accuracy** | **90.0%** |
gate passed
```
The replayed values equal the `smoke@seed` thresholds exactly, so the thresholds are unchanged.

**Re-run 2026-12-03 with the ADR 0009 judge (superseded by the re-judge below):**
```
# Eval summary: all on the full corpus (dataset 2026-12-01.1, ablation none, model claude-sonnet-5-5)
224 graded, 0 skipped, 0 errors, of 224 items.
| **Overall accuracy** | **90.6%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 100.0% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 30.0% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.5 / 4.57 / 3.93 |
| Expected section cited (qualitative) | 96.7% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 90.0% |
| Citations that resolve | 100.0% |
| Latency p50 / p95 | 4.38 s / 15.12 s |
| Cost per query / total | $0.0126 / $2.8272 |
```
Ablations re-run on the same 60 ids (`scripts/ablation_table.py`):
| Ablation | Overall | Numeric | Qualitative pass | Judge-only pass | Expected section cited | Refusal recall | Refusal precision | Citation valid | p50 latency | $/query | graded |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 86.7% | 100.0% | 50.0% | 81.2% | 100.0% | 100.0% | 100.0% | 83.3% | 4.75 s | $0.0159 | 60/60 |
| no-search | 73.3% | 100.0% | 0.0% | 0.0% | 0.0% | 100.0% | 46.2% | 94.1% | 4.04 s | $0.0081 | 60/60 |
| no-postcheck | 66.7% | 78.1% | 18.8% | 81.2% | 100.0% | 100.0% | 100.0% | 58.3% | 4.36 s | $0.0125 | 60/60 |
| vector-only | 81.7% | 100.0% | 31.2% | 62.5% | 93.8% | 100.0% | 100.0% | 77.1% | 4.82 s | $0.0171 | 60/60 |

Smoke re-recorded on a fresh `analyst_seed` (same seed counts as CI: facts 6672, chunks 1022),
then replayed offline with an invalid key: 95.0% overall, qualitative 66.7%, citation valid
93.3%, `gate passed`. The `smoke@seed` floors were raised to those values.

**Same answers re-judged with the ADR 0010 judge (now the committed baseline):**
`uv run python -m analyst.evals.run --regrade evals/results/20261203-194136-all-none --rejudge`
($0.45, no agent calls):
```
| **Overall accuracy** | **91.5%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 100.0% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 36.7% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.63 / 4.57 / 4.17 |
| Expected section cited (qualitative) | 96.7% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 90.9% |
| Citations that resolve | 100.0% |
```
Ablations re-judged the same way:
| Ablation | Overall | Numeric | Qualitative pass | Judge-only pass | Expected section cited | Refusal recall | Refusal precision | Citation valid | p50 latency | $/query | graded |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 86.7% | 100.0% | 50.0% | 87.5% | 100.0% | 100.0% | 100.0% | 83.3% | 4.75 s | $0.0159 | 60/60 |
| no-search | 73.3% | 100.0% | 0.0% | 6.2% | 0.0% | 100.0% | 46.2% | 94.1% | 4.04 s | $0.0081 | 60/60 |
| no-postcheck | 66.7% | 78.1% | 18.8% | 81.2% | 100.0% | 100.0% | 100.0% | 58.3% | 4.36 s | $0.0125 | 60/60 |
| vector-only | 83.3% | 100.0% | 37.5% | 62.5% | 93.8% | 100.0% | 100.0% | 81.2% | 4.82 s | $0.0171 | 60/60 |

Smoke re-recorded on a fresh `analyst_seed` ($0.24) and replayed offline: 95.0% overall,
qualitative 66.7%, citation valid 93.3%, `gate passed`; equal to the floors, so unchanged.

**New live baseline with `read_section` and narrowed citations (ADR 0012, now the committed baseline, 2026-12-08):**
`uv run python -m analyst.evals.run --dataset all --budget 5` (run `20261208-181929-all-none`, $2.95):
```
| **Overall accuracy** | **92.0%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 99.4% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 43.3% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.73 / 4.77 / 4.27 |
| Expected section cited (qualitative) | 96.7% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 91.4% |
| Citations that resolve | 100.0% |
| Latency p50 / p95 | 3.64 s / 13.12 s |
| Cost per query / total | $0.0132 / $2.9476 |
```
Plus three qualitative-only runs: 46.7%, 30.0%, 36.7% ($4.07). The numeric miss (Intuit growth) is an uncited "13.9%" the agent repeated in a plain-text reply to the repair; see ADR 0012. Smoke re-recorded on a scratch `analyst_ci` seed database ($0.25) and replayed: 95.0% overall, `gate passed`, floors unchanged.

**Earlier live baseline with the ADR 0011 post-check (2026-12-08):**
`uv run python -m analyst.evals.run --dataset all --budget 4` (run `20261208-170623-all-none`, $2.90):
```
| **Overall accuracy** | **90.6%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 100.0% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 30.0% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.57 / 4.6 / 3.97 |
| Expected section cited (qualitative) | 96.7% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 90.0% |
| Citations that resolve | 100.0% |
| Latency p50 / p95 | 3.8 s / 13.96 s |
| Cost per query / total | $0.0129 / $2.8994 |
```
Plus three qualitative-only runs (`--dataset qualitative --budget 2`): 43.3%, 40.0%, 40.0%
($3.99). Across four runs the mean is 38.3%, against 28.9% for ADR 0010's three; the per-question
comparison and the drop in flagged sentences are in ADR 0011. The ablation rows above are still
from the ADR 0010 code (not re-run). The CI smoke recording replays unchanged with the new code
on a scratch `analyst_ci` database (seeded with the hash embedder): 95.0% overall, `gate passed`.

**2. README "Results" section (headline numbers, ablation table, 3 failures and what to do): PASS**
See README.md → "Part 5: Evals, and results".

**3. CI green on GitHub: PASS** (PR #6, run 46765215329; the push run 46765154818 also passed)
```
Lint, types, tests                 pass  1m24s
Dependency audit and secret scan   pass  15s
Check for Dockerfile               pass  5s   (Docker build skipped: no Dockerfile until Part 6)
# from the job log:
341 passed, 8 deselected
seeded AAPL, MSFT, NVDA, JPM: facts changed=6672 filings changed=179 filing texts stored=8 chunks=1022 embedded=1022
20 graded, 0 skipped, 0 errors, of 20 items.
| **Overall accuracy** | **90.0%** |
gate passed
```

**Quality checks** (after the review fixes)
```
341 passed, 8 deselected in 119.53s
All checks passed!                      (ruff)
115 files already formatted             (ruff format)
Success: no issues found in 89 source files   (mypy)
No new upgrade operations detected.     (alembic check)
```

**Mutation checks** (`uv run python scripts/mutation_check_part5.py`, run alone): **27/27** caught.
The last 11 are for the review fixes.
```
CAUGHT | numeric tolerance is 0.5% (5%) | 1 failed
CAUGHT | numeric sign must agree (ignored) | 1 failed, 18 passed
CAUGHT | the headline is the first number of the expected kind (any first number) | 1 failed, 18 passed
CAUGHT | a fact citation must match the DB value (any value) | 1 failed
CAUGHT | the headline must be in its cited source (not checked) | 1 failed
CAUGHT | the judge's unsupported sentences fail the citation check (ignored) | 1 failed
CAUGHT | refusal is correct only if it matches the item (always correct) | 1 failed
CAUGHT | items about companies not loaded are skipped (run anyway) | 1 failed
CAUGHT | the budget stops new items (no cap) | 1 failed
CAUGHT | an account-level API error stops the run (keeps calling) | 1 failed
CAUGHT | the gate fails below a threshold (never) | 1 failed
CAUGHT | replay raises when the recording runs out (returns nothing) | 1 failed
CAUGHT | the no-search ablation removes the tool (kept) | 1 failed
CAUGHT | the no-postcheck ablation skips the number check (still checks) | 1 failed
CAUGHT | a judged answer also needs valid citations (judge alone) | 1 failed
CAUGHT | list numbering is not checked as a number (not blanked) | 1 failed
CAUGHT | money needs 2+ significant digits to use rounding (any rounding) | 1 failed, 18 passed
CAUGHT | a loss is not a positive value (ignored) | 1 failed, 18 passed
CAUGHT | a scaled number needs the span's own 'in millions' (any scale) | 1 failed
CAUGHT | a refusal that states a figure must cite it (any refusal passes) | 1 failed
CAUGHT | replay rejects a changed prompt or tools (no check) | 1 failed
CAUGHT | a recording stores the agent fingerprint (not stored) | 1 failed
CAUGHT | the seed corpus uses its pinned prices (data/prices.csv) | 1 failed
CAUGHT | the judge retries once on malformed output (no retry) | 1 failed
CAUGHT | regrade keeps stored citation grades it can't recompute (recomputes from nothing) | 1 failed
CAUGHT | the seed is idempotent (re-stores every filing) | 1 failed
CAUGHT | abbreviations don't end a sentence (split at 'U.S.') | 1 failed
```
The first full run stopped at the regrade mutation: its search string replaced only part of a
line, so the test errored on a syntax error instead of failing. The script refuses to count that
as caught. The string was fixed and the full run repeated.

**part-reviewer findings and what was done**
| # | Finding | Action |
|---|---|---|
| 1 | Qualitative items passed on the judge alone; 10 of 12 passes failed `citation_valid` (92.4% headline inflated) | **Fixed.** Every item needs valid citations to pass. Baseline and ablations regraded offline: 87.9% overall, qualitative 6.9%. README leads with the strict number and says what changed. Test and mutation. |
| 2 | Grader false negatives: list numbering checked as a number; "(In millions)" spans didn't support "$51,574 million" | **Fixed** in the grader. Tests and mutations. The baseline predates stored citation objects, so these can't be re-applied to it; README says citation validity is a slight underestimate. |
| 3 | Replay ignored the system prompt and tools, so a prompt-only change passed the gate; ADR overclaimed | **Fixed.** `agent_sha256` in the recording, `ReplayMismatch` on replay. The recording was stamped (one fingerprint across all 20 items) and the ADR corrected. Judge-prompt changes are still not fingerprinted (documented). Tests and mutations. |
| 4 | `evals.yml` always failed: `--gate` with `all@seed`, which has no thresholds | **Fixed.** The manual live run reports and fails only on a failed run (a live run is stochastic; the thresholds are exact replay values). |
| 5 | The smoke EV item depends on `data/prices.csv`; a price refresh would break CI | **Fixed.** The seed corpus pins `seed_corpus/prices.csv`. The full-corpus EV gold still needs a rebuild after a refresh (ADR 0007). Test and mutation. |
| 6 | The recording meta said dataset `2026-11-24.1` | **Fixed.** Re-stamped `2026-12-01.1` (the smoke items didn't change). |
| 7 | Refusals were never citation-checked, even when they stated figures | **Fixed.** A refusal stating money, a percentage or a multiple must cite it; bare counts ("25 companies") don't count. Old runs keep their stored grade for refusals with citations (no objects stored). Test and mutation. |
| 8 | Rounding tolerance uncapped ("$6" for 6.42); "net loss of $2.0B" passed for +2.0B | **Fixed.** Money needs 2+ significant digits for rounding; a loss before an unsigned amount fails a positive expected value. Tests and mutations. Numeric accuracy unchanged on regrade (100%). |
| 9 | Judge retry untested; errored items add nothing to `--budget` spend | Retry **tested** with a fake client (retry, give-up) and mutation-checked. Errored items' agent tokens are still not counted toward the budget (the trace is lost with the exception). Left as is, noted here. |
| 10 | `ci.yml` ran only on PRs and pushes to main | **Fixed.** Every push. |
| 11 | Version bumped before every check passed | Kept, as in Parts 1-4: the bump ships with the PR. Check 3 and the human labels are listed as open. |
| 12 | Dead PR-comment step in `evals.yml` | **Removed**, with its `pull-requests: write` permission. |
| 13 | README said refused answers have "nothing to cite" | **Fixed:** they are left out of the metric. |
| 14 | EV/Revenue gold comes from the agent's own tool path | Already disclosed. README now says it explicitly. |

**Not verified:**
- **Judge agreement:** measured 2026-12-03 on the 20 human labels (Maxx), from
  `uv run python -m analyst.evals.human_labels agreement`:

  | Dimension | Exact | Within 1 | Mean abs. diff | Judge lower / higher |
  |---|---|---|---|---|
  | correct | 50% | 95% | 0.55 | 8 / 2 |
  | complete | 85% | 100% | 0.15 | 3 / 0 |
  | grounded | 15% | 80% | 1.05 | 17 / 0 |

  Pass/fail (correct and grounded >= 4, the runner's rule) agrees on 40%: the judge passes 7 of
  20, the human 19. The gap is
  almost all grounded, and it is one-sided. The judge's rationales flag 72 sentences, mostly
  ones under a cited bullet or lead-in with no marker of their own (the system prompt says an
  uncited factual sentence is unsupported); only 3 of 20 rationales mention a passage cut off at
  `PASSAGE_CHARS` (3000). So the judge-only pass rates in the baseline are a strict lower bound;
  correct and complete track the human closely.

  **Follow-up the same day (ADR 0009):** the judge now sees which citations cover each sentence.
  Re-judging the same 20 answers (`human_labels rejudge`): grounded within 1 point 80% → 90%,
  mean gap 1.05 → 0.85, pass/fail agreement 40% → 55% (judge passes 10, human 19), flagged
  sentences 72 → 35. The judge is still never more lenient than the human; about 13 of the 35
  flags are the agent commenting on its own search, which the judge is right to flag.

  **Second follow-up (ADR 0010):** the judge also sees each citation's label and a computed
  value's inputs; it had flagged "Micron's fiscal 2025 10-K (filed 2025-10-03)" because the
  date was not in the passage text. Re-judged: pass/fail agreement 55% → 70% (judge passes 13,
  human 19), grounded exact 25% → 50% and within 1 point 90% → 100%, flagged sentences 35 → 21.
  Correct exact 60% → 55% and complete exact 75% → 70% moved slightly the other way.
- **Grader fixes on the baseline: DONE 2026-12-03.** The new live baseline (below) applies fixes
  #2 and #7.


### Part 6 (2026-12-02)

**Check 1: `docker compose up` from a fresh clone gives a working app at localhost. PASS.**
- `git clone` of the branch into an empty folder (no `.env`, no `data/raw`), then
  `docker compose -p footnote-fresh up -d` on spare ports, with a new, empty Postgres volume.
- The app migrated, saw an empty DB and loaded the seed corpus: `facts 6672, chunks 1022,
  embedded 1022`. That took 4 s from `empty database` to `seeded` (pre-computed BGE vectors).
  `/health` was ok.
- **Without a key:**
  - `/companies` returned AAPL, JPM, MSFT, NVDA;
  - `POST /workflows/comps {"ticker":"MSFT"}` succeeded ("EV/Revenue 10.6x vs peer median
    10.7x ...") and the .xlsx downloaded (200, 13,290 bytes);
  - `/ask` returned 503 "ANTHROPIC_API_KEY is not set on the server.";
  - the UI loaded at `/`.
- **With `.env` added:** the Playwright smoke test passed against it with the live model
  (12.2 s). The answer had 4 citations (2 XBRL facts, 1 computed, 1 filing passage), no
  uncited or unverified numbers, and cost $0.041.
- **Memory** (`docker stats`): 140 MiB idle, 312 MiB after a question with onnxruntime's arena
  off (410 MiB with it on).

**Check 2: the deployed URL works and the README links to it. PASS (2026-12-03).**
- Maxx deployed the Render Blueprint: <https://footnote-vau6.onrender.com>. `/health` returned 200 in 0.3 s.
- The Playwright smoke test passed against it with the live model and the generated access
  key: 1 passed in 16.5 s (about $0.04).
- The README's "Try it" line links to it. The access key is not in the repo.

**Check 3: Playwright smoke test (ask a question, see an answer with ≥ 1 citation, open it). PASS.**
`web/e2e/smoke.spec.ts`:
1. asks the question (an example, or `E2E_QUESTION`);
2. waits for the live step list and then the answer;
3. requires at least one footnote and a sources list;
4. opens footnote 1 and checks the side panel has a sec.gov link;
5. opens a filing citation and checks the highlighted passage is non-empty and shows "Exact
   text verified".

`E2E_EXPECT_PASSAGE=1` (CI) fails the test if no filing passage was cited.

| Where | Model | Result |
|---|---|---|
| Local API on the full 25-company DB (NVIDIA margin question) | live | passed, 1.1 min, $0.084 |
| Fresh-clone `docker compose up` (Apple revenue question) | live | passed, 12.2 s, $0.041 |
| CI: the built image, seed corpus (hash), `LLM_MODE=replay` | replayed | passed (run 46822410421, job "Docker build and browser smoke test") |
| Same as CI, emulated locally against `analyst_seed` | replayed | passed, 1.0 s |
| Deployed on Render (https://footnote-vau6.onrender.com), seed corpus | live | passed, 16.5 s |

**Check 4: README polished top to bottom; PROGRESS shows all 6 parts. PASS (2026-12-03).**
The README now opens with, in order:
- the "Try it" line with the deployed link;
- the eval headline table;
- a Mermaid architecture diagram;
- "What I'd build next".

It also has a Part 6 section and a step-by-step "How to use it" guide. PROGRESS lists all 6
parts as done.

**Also verified**
- **Tests:** `pytest`: 380 passed, 8 live deselected. 33 are new API tests on the synthetic
  corpus with a scripted LLM, covering:
  - auth, prefix keys, rate limits, the hourly model-call cap, and the daily cap including
    yesterday's spend;
  - the SSE event order, run storage, and traces with LLM and tool spans;
  - the citation resolver (exact span, hash verify, facts);
  - background comps and downloads restricted to recorded files;
  - restart clean-up, admin stats, and replay-book matching;
  - after the review: unpriced and failed runs still count toward the cap, a run stops
    when its client leaves, workflow traces, untraced 401s and polls, trace pruning, the
    replay corpus guard, and request ids on 422s and 404s.
- **ONNX embedder:** a unit test with a fake session covers CLS pooling, the L2 norm,
  batching, input-name filtering and the query prefix.
- **Smoke eval after the review fixes:** replayed with the gate on the seed DB, 90.0%
  overall; the gate passed.
- **Seed vectors:** a test checks the committed seed vectors cover every chunk the seed makes.
- **Embedder equivalence:** ONNX vs sentence-transformers on 200 stored chunks: max |diff|
  2.4e-7, min cosine 0.99999986. Vs the vectors already in the DB: 2.3e-7.
- **Live model spend in Part 6:** $0.16 of the $3 cap (3 questions).

**Mutation checks** (`uv run python scripts/mutation_check_part6.py`, run alone): **24/24** caught.
The last 8 are for the review fixes. The first run caught 13/16. The three misses were real test gaps:
- a key that is a prefix of the real one was accepted;
- yesterday's spend alone already blocked the call, so "today only" was never tested;
- the download test's `..%2F` path was rejected by routing before the code under test ran.

The tests were tightened, and then all 16 were caught.
```
CAUGHT | a wrong or missing API key is rejected (accepted) | 1 failed
CAUGHT | keys compare in full (any key that is a prefix of a real one matches) | 1 failed
CAUGHT | the per-key request limit applies (never) | 1 failed
CAUGHT | the rate-limit window slides (old requests never expire) | 1 failed
CAUGHT | the hourly model-call limit applies (never) | 1 failed
CAUGHT | the daily spend cap blocks model calls (never) | 1 failed
CAUGHT | the spend cap counts only today's spend (all time) | 1 failed
CAUGHT | downloads only serve files the run recorded (any path under the output dir) | 1 failed
CAUGHT | citation resolve returns the exact span (off by one) | 1 failed
CAUGHT | citation resolve checks the hash (always verified) | 1 failed
CAUGHT | unsafe client request ids are replaced (echoed as given) | 1 failed
CAUGHT | API requests are stored as traces (never) | 1 failed
CAUGHT | the agent streams each tool step (silently) | 1 failed
CAUGHT | runs a restart interrupted are marked failed (left running) | 1 failed
CAUGHT | pre-computed vectors are used only for the same text (any text) | 1 failed
CAUGHT | postgres:// URLs are rewritten for psycopg 3 (left as given) | 2 failed, 1 passed
CAUGHT | an unpriced model's calls count toward the cap (stored as no cost) | 1 failed
CAUGHT | a failed run's paid calls are counted (not counted) | 1 failed
CAUGHT | workflow runs store their own trace (never) | 1 failed
CAUGHT | 401s are not stored as traces (stored) | 1 failed
CAUGHT | old traces are deleted at startup (kept forever) | 1 failed
CAUGHT | replay refuses a corpus it wasn't recorded on (any corpus) | 1 failed
CAUGHT | anthropic mode refuses a model with no price (accepted) | 1 failed
CAUGHT | the ONNX embedder pools the CLS token (mean of all tokens) | 1 failed
```

**part-reviewer findings and what was done**
| # | Finding | Action |
|---|---|---|
| 1 | The spend cap ignored runs whose cost was unknown (a model not in `PRICES`, or a server-side fallback model) | **Fixed.** Each model call is costed as it happens; an unpriced model counts at the highest known prices. The server refuses `anthropic` mode with an unpriced `ANTHROPIC_MODEL`. Tests and mutations. |
| 2 | Failed or abandoned asks: their spend wasn't counted, a disconnected client's run kept calling the model, and the ADR understated the overshoot | **Fixed.** The running cost is stored even when the run fails. A disconnect stops the run at its next model or tool call (status `cancelled`). The ADR now says the cap can overshoot by the runs in flight (at most 4). Tests and mutations. |
| 3 | 1 s workflow polling could use up the shared per-key limit, and one failed poll stopped polling for good | **Fixed.** Polls every 3 s. A failed poll shows a note and retries after 10 s. Status polls aren't stored as traces. |
| 4 | A generated key containing `+` breaks a `?key=` link | **Fixed.** The UI turns a space back into `+`; DEPLOY says so. |
| 5 | Local compose exposed an open, model-backed API to the LAN and trusted any `X-Forwarded-For` | **Fixed.** Compose binds `127.0.0.1`; `FORWARDED_ALLOW_IPS` defaults to loopback, and Render sets `*`. |
| 6 | Replay mode on another corpus could show citations that don't support the sentence | **Fixed.** The server refuses replay unless the DB is the hash-embedded seed. The docs call replay CI-only. Test and mutation. |
| 7 | The workflow span was never stored; `obs.span` was dead code | **Fixed.** A workflow run stores its own trace (same request id) with a span per step. The dead helper was removed and the README reworded. Test and mutation. |
| 8 | The spend-cap DB query ran on the event loop | **Fixed.** `/ask` runs the guard in a thread (`asyncio.to_thread`). |
| 9 | `.env.example` lacks the new names | Needs Maxx (Claude Code can't read it). Listed in Notes for Maxx. |
| 10 | Traces grow without limit; 401s and polls are stored | **Fixed.** 401s and status polls aren't stored, and traces older than `TRACE_RETENTION_DAYS` (30) are deleted at startup. Tests and mutations. |
| 11 | A call the spend cap refused still used up an hourly slot | **Fixed.** The cap is checked first. |
| 12 | Test gaps: `OnnxEmbedder`, replay 503 over HTTP | **Fixed.** A unit test with a fake session and tokenizer (and a mutation); an HTTP replay test. Keep-alive and trace-store failure are still untested. |
| 13 | Doc mismatches ($14 vs $13, "deployed demo" listed as built, the ADR overshoot) | **Fixed.** |
| 14 | The citation panel showed a red badge when there was no hash; the fact view kept a stale error | **Fixed.** A neutral "Not hash-checked" badge; the error is cleared. |
| 15 | Two CI lines had lost their `\` continuations | **Fixed.** |
| 16 | Everyone with the shared key sees everyone's questions; the key can sit in edge logs | Documented in DEPLOY (step 6) and ADR 0008. Per-user history needs accounts (ADR 0008, "revisit"). |
| 17 | Routing 404s and validation 422s had no `request_id` in the body | **Fixed.** Handlers for Starlette's `HTTPException` and `RequestValidationError`. Test. |
| 18 | `.gitleaksignore` entries are tied to commit SHAs, so a squash merge would fail gitleaks on main | **Fixed.** Inline `gitleaks:allow` on both lines as well. |
| 19 | The ONNX path would load BGE's revision for any model name | **Fixed.** It refuses a model other than BGE with a clear message. |

**CI:** gitleaks flagged the two fake test keys (`tests/test_api.py` `KEY`, and the CI browser
test's key). They are listed in `.gitleaksignore` as reviewed false positives.

**Not verified:**
- **On the deploy:** only the smoke test (one question) has run. Render's 512 MB limit under
  a tearsheet run is still untested there.
- **Real Excel:** the downloaded comps file was checked by size and zip header only here (Part 4
  verified the workbook itself).
- **Browsers:** Playwright ran Chromium only.
- **The loopback port binding** was added after the fresh-clone test. It changes only which
  interface the port listens on.

## Notes for Maxx
<!-- Anything the user has to do by hand (keys, Docker, accounts). -->
- `.env` holds your `SEC_USER_AGENT` (you created it). It is gitignored.
- The project's Postgres runs on **localhost:5433** (container `footnote-db-1`), because your frontdesk-agent db and a native Postgres already use 5432.
- `data/raw/` (918 MB, gitignored) is the SEC cache. Deleting it means the next ingest re-downloads (~6 min).
- To pull new filings later: `uv run python -m analyst.edgar.ingest --universe data/universe.csv --refresh`.
- **P2 incident (fixed):** during Part 2 a test-setup change made `create_all(checkfirst=True)` see the real `public` tables through the search path, so the test fixture's TRUNCATE emptied your dev DB's `companies`, `filings` and `facts`. I rebuilt them from `data/raw/` with 0 SEC requests (`companies=25 filings=230954 facts=823354`, the same as Part 1's rebuild) and deleted only the synthetic test rows afterwards. Tests now always create their own tables and refuse to truncate unless every table resolves to the test schema (mutation-checked).
- Real embeddings need `uv sync --extra dev --extra ml` (CPU torch, ~1 GB). The first run downloads the models to `~/.cache/huggingface`. Full index: ~70 s to parse, ~30 min to embed.
- Embedding runs were killed twice by Claude Code for low memory. Re-running `python -m analyst.retrieval.index` picks up where it stopped. The embedder now loads columns, not ORM objects, so memory stays flat.
- `analyst_exp` is a scratch DB in the same container (450-token chunks with headers, embedded; the ADR 0004 comparison). Keep it for Part 5 or drop it: `docker exec footnote-db-1 dropdb -U analyst analyst_exp`.
- **Prices:** `data/prices.csv` has closes to 2026-11-23 (Yahoo Finance). Refresh before a demo with `uv run python scripts/fetch_prices.py`; a stale file just means older prices, and each answer cites the price date.
- The live check costs about $0.14-0.17 per run of the 7 questions (`uv run pytest -m live tests/test_agent_live.py -s`).
- **Optional: open one comps workbook in real Excel** (Excel for the web works; Excel desktop isn't installed). LibreOffice already recalculated all three with no errors. A screenshot of the Comps sheet would fill the README placeholder.
- **Part 5, the 20 human labels: DONE 2026-12-03.** Results under Part 5 "Judge agreement".
- `analyst_seed` is the seed-only DB used to record the CI smoke replay. Keep it for re-recording after prompt changes (ADR 0007), or drop it: `docker exec footnote-db-1 dropdb -U analyst analyst_seed`.
- **Part 6, deploy (check 2): DONE 2026-12-03** (<https://footnote-vau6.onrender.com>). For reference, the steps were in `docs/DEPLOY.md`. In short: merge the PR, create a
  Render account with a payment method, then New > Blueprint > this repo. Paste
  `ANTHROPIC_API_KEY` and `SEC_USER_AGENT` when asked, and Apply. Copy the generated `API_KEYS`
  value and open `https://<service>.onrender.com/?key=<it>`. Then tell Claude Code the URL so it
  can run the smoke test against it and fill in the README's "Try it" line. Hosting is about
  $13/month. Model spend is capped at `DAILY_SPEND_CAP_USD` ($3/day).
- **`.env.example`:** Claude Code can't read or edit it. Please add the new optional names
  (all documented in `docs/DEPLOY.md`): `API_KEYS`, `DAILY_SPEND_CAP_USD`,
  `MODEL_CALLS_PER_HOUR`, `RATE_LIMIT_PER_MINUTE`, `LLM_MODE`, `PRICES_PATH`, `LOG_JSON`,
  `FORWARDED_ALLOW_IPS`, `TRACE_RETENTION_DAYS`.
- **Local Docker:** `docker compose up` now also starts the app on 127.0.0.1:8000, against your existing
  `analyst` DB (all 25 companies; it doesn't re-seed a DB that has data). `docker compose up -d db`
  starts only Postgres, as before.
- The fresh-clone test left a compose project `footnote-fresh` (app + db + volumes). Remove it
  with `docker compose -p footnote-fresh down -v`, or Claude Code can.
- After merging: tag `v0.6.0` on main.
