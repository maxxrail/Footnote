# Footnote (analyst-agent)

An AI financial analyst for public companies. Ask a question in plain English and get an
answer where **every number is computed deterministically and every claim is cited** to a
specific SEC filing passage or XBRL fact. Click a footnote and you see the exact passage,
highlighted, with a link to the filing on sec.gov. It also runs banker workflows end to end:
public comps to a formula-driven Excel sheet, one-page tearsheets, and earnings briefs.

**Try it:** <https://footnote-vau6.onrender.com>
The demo needs an access key, because it calls a paid model; ask me for a link with one.
Or run it locally in one command: `docker compose up` (step by step: [How to use it](#how-to-use-it)).

> Status: all 6 parts built and deployed (v0.7.0: Part 5 follow-ups, ADRs 0009-0012). See [PROGRESS.md](PROGRESS.md).

## How to use it

You can run it two ways. **A** is one command with Docker and four companies. **B** is the
full developer setup with all 25 companies. Start with A.

### A. Run the app with Docker (about 5 minutes)

**What you need:**
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), installed and running.
- [Git](https://git-scm.com/downloads), or GitHub Desktop.
- An [Anthropic API key](https://console.anthropic.com/), only for asking questions and running the
  tearsheet and earnings brief. Comps, citations, History and Admin work without one.

**1. Get the code.**
```powershell
git clone https://github.com/maxxrail/Footnote.git
cd Footnote
```

**2. (Optional) Add your model key.** Create a file named `.env` in the `Footnote` folder with
this line:
```
ANTHROPIC_API_KEY=sk-ant-...
```
`.env` is gitignored, so the key never gets committed. Without it, skip to step 3: everything
except asking questions and the tearsheet and earnings brief still works.

**3. Start it.**
```powershell
docker compose up --build
```
The first build takes a few minutes. On first start it creates the database and loads four
companies (Apple, Microsoft, NVIDIA, JPMorgan) from files in the repo, with no SEC calls. It is
ready when the log stops scrolling and <http://localhost:8000> loads (about a minute after the build).

**4. Open the app** at <http://localhost:8000>. It is only reachable from your own computer.
No access key is needed locally. On the deployed demo a box asks for one; paste the key you
were given, or open a link with `?key=...` at the end.

**5. Ask a question** (the **Ask** tab):
1. Type a question about a covered company, or click one of the example questions. For
   instance: *"How did NVIDIA's operating margin trend over the last three fiscal years, and
   why?"*
2. Press Enter. The steps appear while the agent works: each search, each XBRL lookup and each
   calculation. An answer usually takes 3 to 15 seconds and about $0.01 to $0.05.
3. Read the answer. Every number and claim has a footnote marker like `[1]`.
4. Click a footnote. The side panel shows its source:
   - a **filing passage**, highlighted in its surrounding text, with a check that the text still
     matches and a link to the filing on sec.gov;
   - or an **XBRL fact** (concept, period, unit, accession number);
   - or a **computation** (for example growth or a margin), with the facts it was computed from.
5. Questions about companies or data that aren't loaded get a refusal that explains what's
   missing, never a guess.

**6. Make a banker deliverable** (the **Workflows** tab):
1. Pick a workflow:
   - **Comps:** an Excel workbook of trading multiples with live formulas. Free, no model.
   - **Tearsheet:** a one-page PDF (plus Markdown and a chart). About $0.04.
   - **Earnings brief:** the latest quarter against the same quarter last year, in Markdown.
     About $0.05.
2. Pick a company. For comps you can also type peers, comma-separated (for example
   `ORCL,CRM,ADBE`). Leave it empty to use the company's default peer group.
3. Click **Run**. The status updates on its own. When it says *succeeded*, click each file to
   download it.

Finished examples are in [`examples/`](examples/) if you want to see the outputs first.

**7. See past runs and usage.**
- **History:** every question and workflow, with its cost and latency. Click a question to
  reopen its answer.
- **Admin:** questions per day, p50/p95 latency, spend against the daily cap, the eval
  baseline, and a step-by-step timeline (trace) of any request.

**8. Stop it.** Press `Ctrl+C` in the terminal, or run `docker compose down`. Your data stays
for next time. To start fresh, run `docker compose down -v`, which also deletes the database
and generated files.

**If something goes wrong:**
| Problem | Fix |
|---|---|
| `port is already allocated` on 8000 or 5433 | Something else uses the port. Set another one, e.g. `$env:APP_HOST_PORT=8001; docker compose up` (or `POSTGRES_HOST_PORT` for the database), then open that port. |
| Asking a question fails with a model or key error | Check `ANTHROPIC_API_KEY` in `.env`, then run `docker compose up -d app` to restart with it. |
| "Today's model spend cap … is reached" | Locally the cap is $2/day. Raise it with `DAILY_SPEND_CAP_USD=5` in `.env`, then restart the app. |
| Changes after a `git pull` don't show up | Rebuild: `docker compose up --build`. |

### B. Full developer setup (all 25 companies)

The first SEC download takes about 6 minutes and embedding about 30 minutes; after that,
re-runs are cached. You also need [uv](https://docs.astral.sh/uv/) and
[Node.js 22](https://nodejs.org/).

1. Copy the settings file and fill it in:
   ```powershell
   copy .env.example .env
   ```
   In `.env`, set `SEC_USER_AGENT="Your Name you@example.com"` (the SEC requires a name and
   email) and `ANTHROPIC_API_KEY`.
2. Start the database (Postgres on port 5433) and install everything:
   ```powershell
   docker compose up -d db
   uv sync --extra dev --extra ml
   uv run alembic upgrade head
   ```
3. Load the companies in [`data/universe.csv`](data/universe.csv) from SEC EDGAR, then index the
   filings for search:
   ```powershell
   uv run python -m analyst.edgar.ingest --universe data/universe.csv
   uv run python -m analyst.retrieval.index
   ```
4. Build the web UI and start the app on <http://localhost:8000>:
   ```powershell
   cd web; npm ci; npm run build; cd ..
   uv run python -m analyst.api
   ```
   For UI work, run `cd web; npm run dev` for hot reload on <http://localhost:5173>. It forwards
   API calls to port 8000.
5. Or skip the UI and use the command line:
   ```powershell
   uv run python -m analyst.agent.ask "What was Microsoft's revenue growth last fiscal year?"
   uv run python -m analyst.workflows run comps --ticker MSFT --peers ORCL,CRM,ADBE
   uv run python -m analyst.workflows run tearsheet --ticker NVDA
   uv run python -m analyst.edgar.show AAPL revenue       # a company's figures, with sources
   ```
   Workflow outputs go to `output/`.
6. Run the checks (offline: no network, no model calls):
   ```powershell
   uv run ruff check . ; uv run mypy ; uv run pytest -rs
   ```

To deploy your own copy online, see [docs/DEPLOY.md](docs/DEPLOY.md).

## Eval results (live, 224 items, 25 companies)

| Metric | Value |
|---|---|
| **Overall accuracy** (an answer passes only if it is right **and** its citations are valid) | **92.0%** |
| Numeric questions (179, gold from XBRL via tested Python): right and cited | 99.4% |
| Should-refuse questions (15): refused, no invented figures | 100.0% |
| Qualitative (30): judge says correct and grounded **and** every citation checks out | 43.3% on this run, 39.2% mean over 4 runs (83.3% on the judge alone) |
| Citations that resolve to their exact source text | 100.0% |
| Latency p50 / p95; cost per question | 3.6 s / 13.1 s; $0.013 |

The qualitative number is strict on purpose: the grader fails an answer for a single
unsupported sentence. The judge was checked against 20 human labels and adjusted to read
citations the way a person does ([ADR 0009](docs/adr/0009-judge-citation-coverage.md),
[ADR 0010](docs/adr/0010-judge-sees-citation-labels.md)); it now agrees with the person on
pass/fail for 14 of 20. The qualitative number also swings from run to run (20% to 37% for
one version of the agent on the same 30 questions, 30% to 47% for the current one; see
[ADR 0011](docs/adr/0011-every-claim-needs-a-citation.md) and
[ADR 0012](docs/adr/0012-cite-what-the-agent-read.md)). See [what fails and what I'd do about it](#three-failures-and-what-id-do-about-them),
and the [ablations](#ablations) for what each component buys.

## How it works

```mermaid
flowchart LR
    U[Browser: React UI] -- "POST /ask (SSE)" --> API[FastAPI]
    API --> L[Agent loop<br/>Claude tool use, max 10 steps]
    L -- tool calls --> T{Tools}
    T --> X[get_financials<br/>XBRL facts]
    T --> M[compute<br/>analyst.metrics, tested Python]
    T --> S[search_filings<br/>Postgres FTS + pgvector]
    X & M & S --> R[(Postgres<br/>facts, filing text, chunks)]
    L -- submit_answer --> P[Number post-check<br/>each number matches its cited source]
    P -- one repair turn --> L
    P -- answer + citations --> API
    API -- runs, traces, cost --> R
    API -- "GET /citations/resolve" --> R
    E[SEC EDGAR] -- ingest, cached on disk --> R
```

- **The model never does arithmetic.** It picks tools; growth, margins and multiples come from
  `analyst/metrics`, with unit tests. A post-check rejects any number that doesn't match the
  tool output it cites, and the model gets one turn to fix it.
- **Every citation is checkable.** A filing citation is an accession number, a character span
  and the sha256 of the cited text; an XBRL citation names the fact id.
- **Refuse rather than guess.** Companies outside the 25-company universe, and facts that
  aren't in the filings, are refused.

## What I'd build next

1. **CRM and data-room connectors.** Bring a deal team's own notes, CIMs and models in as cited
   sources next to the filings, with per-user permissions on what the agent can read.
2. **An Excel add-in.** Comps already come out as live formulas with a cited inputs sheet; next
   is building and refreshing them inside the banker's own workbook.
3. **Earnings-call transcripts.** Ingest transcripts with speaker and timestamp spans, so "what
   did management say about margins" cites the call as precisely as the 10-K.
4. **Private-company data.** The same cited-answer contract over private-market sources, with
   stricter confidence and refusal rules where the data is thinner.
5. **Citation grading in production.** Run `citation_valid` on live answers and flag
   unsupported sentences to the user, not only in the eval (failure 1 below).

## What's inside (built in 6 parts)
1. **Data layer**: SEC EDGAR + XBRL ingestion into Postgres, normalized and traceable
2. **Retrieval**: section-aware hybrid search over 10-K/10-Q text with span-level citations
3. **Agent**: tool-using LLM analyst; math only in tested Python; number post-check; honest refusals
4. **Deliverables**: comps → Excel (live formulas), tearsheet PDF, earnings brief
5. **Evals**: auto-generated golden set from XBRL ground truth, citation validity, ablations, CI gate
6. **Product**: FastAPI + React UI with clickable citations, Docker, a deploy blueprint, cost/latency tracing

## Building it with Claude Code
Open this folder in Claude Code and paste the prompt at the bottom of
`docs/parts/PART-N.md` for the current part (see `PROGRESS.md`). Claude Code reads
`CLAUDE.md` for the rules and builds one part per session.

## Part 1: Financial data layer

Pulls companies, filings and XBRL facts from SEC EDGAR into Postgres. Every value keeps its
provenance: concept, period, unit, filing accession and a fact id.

- **SEC client** (`analyst/edgar/client.py`): sends `SEC_USER_AGENT` on every request,
  stays under 8 req/s, retries 429/5xx with backoff, and caches every response under
  `data/raw/`, so re-runs cost no SEC requests.
- **Normalizer** (`analyst/edgar/concepts.py`): companies tag the same line item
  differently and change tags over time. Thirteen canonical items (`revenue`, `net_income`,
  `eps_diluted`, `total_assets`, `cash`, `total_debt`, `operating_cash_flow`, `capex`, …)
  map to ordered candidate tags. `get_series(session, cik, "revenue", "FY")` returns one
  value per period, from annual 10-K facts with ~365-day durations. When a value was
  restated, the latest filing wins. Each point carries its fact id and accession.
- **Quarters**: `--period Q` labels rows with the company's own fiscal year and quarter.
  Q4 isn't in any 10-Q, so for flow items like revenue it is derived as FY − (Q1+Q2+Q3) in
  `analyst/metrics/quarters.py`, with all four source facts cited. It is never derived for EPS.
- **Ingest** is idempotent: upserts write only rows whose values changed. It also saves
  the last 3 10-K and 4 10-Q documents to `data/raw/filings/` for Part 2.

```powershell
copy .env.example .env                 # set SEC_USER_AGENT="Your Name you@example.com"
docker compose up -d db                # Postgres on localhost:5433
uv sync --extra dev
uv run alembic upgrade head
uv run python -m analyst.edgar.ingest --universe data/universe.csv   # ~6 min cold, 0 requests warm
uv run python -m analyst.edgar.ingest --tickers AAPL MSFT            # or a few tickers
uv run python -m analyst.edgar.show AAPL revenue                     # FY table with accessions
uv run python -m analyst.edgar.show MSFT revenue --period Q
uv run pytest -rs                      # offline: recorded fixtures, no network
```

Re-fetch new filings with `--refresh`. Design notes: [ADR 0001](docs/adr/0001-idempotent-cached-ingest.md)
(caching and idempotency) and [ADR 0002](docs/adr/0002-per-period-concept-fallback.md)
(concept fallback).

## Part 2: Filing search with citations

Searches the text of the downloaded 10-Ks and 10-Qs and returns passages as citations:
accession, form, filing date, company, section, an exact character span into the stored
filing text, a snippet and the sec.gov URL. `resolve(citation)` returns exactly the cited
text, so every quote the agent makes later can be checked.

- **Parser** (`analyst/retrieval/parse.py`): HTML → clean text (inline XBRL header, hidden
  blocks, running headers/footers and page numbers dropped; tables kept as `a | b | c` rows).
  It labels each 10-K Item and 10-Q Part/Item, skipping the table of contents and the
  cross-reference indexes some filers put at the end ([ADR 0003](docs/adr/0003-section-detection.md)).
  Item 1A and Item 7 are found in **75/75** 10-Ks. 69/75 (92%) are substantive (≥ 2,000
  chars); WFC and USB put both in Exhibit 13, which isn't downloaded yet.
- **Chunker** (`chunk.py`): ~800-token chunks, ~100-token overlap, never across a section.
- **Index**: `filing_texts` (the clean text, stored once), `filing_sections`, and `chunks`
  with a pgvector HNSW index and a Postgres full-text GIN index. Embeddings come from
  `BAAI/bge-small-en-v1.5`, run locally on CPU (free).
- **Search** (`search.py`): vector top-50 + full-text top-50, fused with Reciprocal Rank
  Fusion, optional cross-encoder rerank, filters on company, form, section and date.

Each chunk is indexed and embedded with a short header ("Texas Instruments Inc (TXN), 10-K
filed 2025-02-14. Item 1: Business."), because filing text says "we", not the company's name.
The header is never part of a citation.

Retrieval eval, recall@5, open (all 25 companies) / ticker-filtered. A hit means the right
company and the right section appear in the top 5. Gold = 15 hand-written queries
(`tests/fixtures/retrieval_gold.yaml`). Held-out = 10 more, committed before the header change
was measured (`tests/fixtures/retrieval_holdout.yaml`):

| Retriever | gold (15) | held-out (10) | s/query (CPU) |
|---|---|---|---|
| vector-only (bge-small) | 15 / 15 | 10 / 10 | 0.48 |
| full-text-only (Postgres FTS + IDF, "BM25" leg) | 14 / 14 | 8 / 8 | 0.18 |
| hybrid (RRF) | 14 / 14 | 10 / 10 | 0.21 |
| hybrid + cross-encoder rerank | **15 / 15** | **10 / 10** | 7.61 |

The spec's target "hybrid ≥ both" is **met on the held-out set** (10 = 10 > 8) and **not on the
gold set**, where hybrid trails vector by one query (`orcl-capex`). Rerank gets every query but
is slow on CPU, so it's off by default. 450-token chunks tie with 800 (24/25 hybrid over all 25
queries), so chunks stay at 800. Details: [ADR 0004](docs/adr/0004-hybrid-retrieval.md).

```powershell
uv sync --extra dev --extra ml          # ml = sentence-transformers + torch (CPU)
uv run alembic upgrade head
uv run python -m analyst.retrieval.index              # parse + chunk + embed (~30 min on CPU)
uv run python -m analyst.retrieval.cli "supply chain risk" --ticker NVDA
uv run python -m analyst.retrieval.cli "goodwill impairment" --section "Item 7" --form 10-K -k 5
uv run python -m analyst.retrieval.evaluate --misses  # recall@5 on the 15-query gold set
uv run python -m analyst.retrieval.evaluate --misses --gold tests/fixtures/retrieval_holdout.yaml
uv run python scripts/section_survey.py               # section-detection stats
```

## Part 3: The analyst agent

Ask a question in plain English; get a short answer where every number and claim carries
a footnote to an XBRL fact, a computed value (with its formula and the facts behind it) or
an exact span of filing text.

```mermaid
flowchart LR
    Q[Question] --> L[Agent loop<br/>analyst/agent/loop.py<br/>max 10 steps]
    L <-->|tool calls / results| C[Claude<br/>LLMClient protocol]
    L --> T{Tools<br/>analyst/agent/tools.py}
    T --> R[resolve_company<br/>list_peers]
    T --> F[get_financials]
    T --> M[compute]
    T --> S[search_filings]
    R --> U[(data/universe.csv)]
    F --> DB[(Postgres<br/>facts, filings)]
    M --> MET[analyst/metrics<br/>pure Decimal math]
    MET --> DB
    MET --> P[(data/prices.csv)]
    S --> IDX[(chunks<br/>pgvector + FTS)]
    T -->|every item gets a ref| REG[Citation registry<br/>fact / computed / filing span]
    C -->|submit_answer| PC{Number post-check<br/>analyst/agent/postcheck.py}
    PC -->|numbers match tool output,<br/>all cited| A[Answer<br/>text + citations + trace]
    PC -->|mismatch: one repair turn| C
    REG --> A
```

- **The model never does arithmetic.** Reported values come from `get_financials` (XBRL
  facts, Q4 derived as FY − Q1−Q3 and cited to all four facts). Everything derived (growth,
  CAGR, LTM, margins, EBITDA, market cap, EV, EV/Revenue, EV/EBITDA, P/E, net debt/EBITDA,
  peer median/mean/quartiles) comes from `compute`, which calls pure functions in
  `analyst/metrics/` (100% test coverage). Each result is a `Computed(value, formula, inputs)`
  whose inputs name their facts.
- **Every number is checked against its citation.** When the model submits its answer, a
  post-check pulls every number out of the text and requires it to match a value of the
  `[^n]` ref cited in the same sentence: same kind (%, x, dollars vs shares), a sign that
  agrees ("fell 25%" fails against +25%; a loss written as "net income was $18.76B" fails),
  within the rounding it was written with
  ("$1.5 billion" matches 1,523,000,000; "$1.6 billion" doesn't). Only typed tool values
  count (never ids, dates or accession numbers). A failure gets one repair turn inside the
  10-step limit; if it still fails, the answer comes back flagged (`unverified_numbers`,
  `miscited_numbers`, `uncited_numbers`) at low confidence, never passed silently.
  Limits: claims without numbers are not checked for a citation, and small counts before a
  count word ("3 years") are treated as labels ([ADR 0005](docs/adr/0005-agent-loop-and-number-postcheck.md)).
- **Refuse rather than guess.** Companies outside `data/universe.csv` and line items a
  company doesn't report come back from the tools as "not in the filings"; a P/E with
  negative earnings is `None` with a note.
- **Trace and cost.** Every model call and tool call is timed; tokens and dollars are summed
  per run (Sonnet 5.5 prices in `analyst/llm/client.py`).
- **Prices are the weak spot.** SEC filings have no market prices, so multiples read
  `data/prices.csv` (`ticker,date,close`). `uv run python scripts/fetch_prices.py` refreshes
  it with completed daily closes from Yahoo Finance's public chart API (the file in the repo has
  closes up to 2026-11-23). Every result that uses a price cites the row it used. Market cap
  multiplies today's price by the latest reported share count. A count older than 400 days
  before the latest balance sheet is refused: Citigroup, PNC and Workday last tagged one 12-16
  years ago. Between 100 and 400 days it's used, with an age note. A stock split after that
  date would not be caught.

```powershell
uv run python -m analyst.agent.ask "How did NVIDIA's operating margin trend over the last three fiscal years?"
uv run python -m analyst.agent.ask "..." --json         # full Answer: citations, trace, usage
uv run pytest -m live tests/test_agent_live.py -s       # the 5 sample questions + refusals (costs ~$)
uv run python scripts/fetch_prices.py                   # refresh data/prices.csv (25 requests)
uv run python scripts/mutation_check_part3.py           # 48 guarantees, each broken once
```

## Part 4: Banker deliverables

Three workflows that produce files, not chat answers. Open them in [`examples/`](examples/)
without running anything.

| Workflow | Output | Example |
|---|---|---|
| Public comps | Excel workbook with live formulas | [`comps_MSFT`](examples/comps_MSFT_2026-11-24.xlsx), [`comps_NVDA`](examples/comps_NVDA_2026-11-24.xlsx), [`comps_JPM`](examples/comps_JPM_2026-11-24.xlsx) |
| Tearsheet | One-page PDF (+ Markdown, chart PNG) | [`tearsheet_NVDA.pdf`](examples/tearsheet_NVDA_2026-11-24.pdf) |
| Earnings brief | Markdown | [`earnings_MSFT_FY2027Q1.md`](examples/earnings_MSFT_FY2027Q1.md) |

```powershell
uv run python -m analyst.workflows run comps --ticker MSFT                 # deterministic, free
uv run python -m analyst.workflows run comps --ticker MSFT --peers ORCL,CRM,ADBE
uv run python -m analyst.workflows run tearsheet --ticker NVDA             # ~$0.04 (agent steps)
uv run python -m analyst.workflows run earnings --ticker MSFT              # ~$0.05
uv run python scripts/mutation_check_part4.py                              # 25 guarantees, each broken once
```

Every run is stored in the `workflow_runs` table: inputs, status, output paths, a trace of
every step (deterministic or agent) with timings, and its dollar cost.

**Comps workbook** ([ADR 0006](docs/adr/0006-comps-workbook.md))
- **Inputs:** raw values in blue (price, shares, debt, cash, revenue, operating income, D&A,
  net income). Hover any value for its filing (concept, period, form, accession, fact id) or
  its price row.
- **Comps:** market cap, EV, EBITDA, EV/Revenue, EV/EBITDA and P/E are **Excel formulas** on
  Inputs, in black. "NM" appears when an input is missing or a denominator isn't positive.
  Median, mean and 25th/75th percentiles cover the peers only (Excel skips "NM"); `n` counts the
  peers with a value. Frozen header, `0.0x` multiples, $ in millions.
- **Sources:** every filing used, with its sec.gov link.
- **Tests:** they recalculate the workbook with the `formulas` package and compare every cell
  to `analyst.metrics`.
- **Limits:**
  - Revenue and net income are usually LTM, but EBITDA often falls back to the latest fiscal
    year, because quarterly D&A is rarely tagged. Each row's basis is shown.
  - For banks only P/E is meaningful.

<!-- Screenshot placeholder: Comps sheet of examples/comps_MSFT_2026-11-24.xlsx opened in Excel -->
_[Screenshot: the Comps sheet in Excel goes here once it's opened by hand.]_

**Tearsheet**
- **Business:** the agent summarizes the latest 10-K's Item 1, cited.
- **Financial summary:** the last 5 fiscal years from XBRL, one footnote per row with its facts.
- **Margin chart:** computed in `analyst.metrics`.
- **Top 5 risk factors:** the agent reads Item 1A, cited.
- **Valuation snapshot:** from the comps workflow.
- **Checks:** agent sections go through the number post-check and are labelled if flagged. A
  stock split that leaves early EPS values unadjusted is detected and noted (NVIDIA FY2022 →
  FY2023, 10.1x).

![Tearsheet page 1](docs/img/tearsheet_NVDA_page1.png)

**Earnings brief** (latest 10-Q vs the same quarter a year earlier)
- **Key metric deltas:** computed, including margin changes in percentage points.
- **MD&A drivers:** the agent cites the MD&A, and its numbers must match the computed deltas.
- **Risk factors:** a paragraph diff of the 10-Q's Item 1A against the prior 10-K's. If nothing
  is new, the brief cites the 10-Q's own "no material changes" line and makes no model call.
  Otherwise the agent summarizes the new paragraphs.

## Part 5: Evals, and results

The eval set is dataset `2026-12-01.1` in `analyst/evals/datasets/`:
- **179 numeric items** generated from XBRL by `build_gold.py`. The expected value comes from
  `analyst.metrics`, never from a model. Templates: FY revenue, net income, diluted EPS, quarterly
  revenue, revenue growth, 3-year CAGR, operating margin, EV/Revenue.
- **30 qualitative items**, hand-written, each with the expected filing section and its key points.
- **15 items that should be refused.**

The graders are in `analyst/evals/graders.py`:
- **numeric_match:** the headline number must be within 0.5%, or match at its written rounding
  (money needs at least 2 significant digits for that, so "$6" is not an answer for 6.42), with
  the right sign. "Net loss of $2.0B" fails a positive expected value.
- **citation_valid:** every citation must resolve and support its sentence. It checks numbers
  first and falls back to the judge's list of unsupported sentences.
- **refusal_correct:** the answer is a refusal if and only if it should be.
- **LLM judge:** scores correct, complete and grounded from 1 to 5 against the gold key points.

**An item passes only if its citations are valid too.** That covers numeric and qualitative
answers, and refusals that state a figure. This follows the project's hard rule that an uncited
claim is a bug.

The runner is `uv run python -m analyst.evals.run --dataset all --concurrency 4`.
`--regrade <run dir>` re-applies the current graders to a saved run with no model calls;
add `--rejudge` to score its stored answers with the live judge (no agent calls).

### Results

Live run on the full 25-company corpus with `claude-sonnet-5-5` (agent and judge), 2026-12-08,
with the claim post-check from [ADR 0011](docs/adr/0011-every-claim-needs-a-citation.md),
citations narrowed to what the agent read plus `read_section`
([ADR 0012](docs/adr/0012-cite-what-the-agent-read.md)), and the judge from
[ADR 0010](docs/adr/0010-judge-sees-citation-labels.md).
The full summary is in [`evals/baseline/summary.md`](evals/baseline/summary.md).

| Metric | Value |
|---|---|
| **Overall accuracy** (224 graded) | **92.0%** |
| Numeric accuracy: right and cited (179 items) | 99.4% |
| Refusals: refused when it should, with any figures cited (15 items) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| **Qualitative pass: judge correct and grounded ≥ 4, and citations valid** (30) | **43.3%** (13/30); 39.2% mean over 4 runs |
| Qualitative pass on the judge alone, before the citation check | 83.3% (25/30) |
| Judge means: correct / complete / grounded (1-5) | 4.73 / 4.77 / 4.27 |
| Expected section cited (qualitative) | 96.7% |
| Citation valid (answers whose citations all resolve and support them) | 91.4% |
| Citations that resolve | 100.0% |
| Latency p50 / p95 | 3.64 s / 13.12 s |
| Cost per query / total | $0.013 / $2.95 |

How to read these numbers:
- **Numeric 99.4% is easy mode.** The one miss (Intuit's growth) has the right number, 13.9%,
  but the agent answered the post-check's repair request in plain text and left it uncited, so
  it is flagged with low confidence; every earlier full run scored 100%. Each numeric question maps straight onto a tool that reads the
  same XBRL the gold came from, so it tests the pipeline (resolve company, pick the period, call
  the metric, restate it) rather than reasoning. EV/Revenue gold even comes from the same tool
  path the agent calls. I spot-checked 10 answers by hand, across 7 of the 8 templates, and the
  grading was right in every case. The grader itself is mutation-checked.
- **Qualitative is where the work is.** 17 of 30 qualitative answers fail the strict bar. In 16 of
  those 17 the facts were right (judge correct ≥ 4), and 12 pass the judge's scores but fail the
  citation check. Uncited sentences and the agent describing its own search ("the excerpts I
  retrieved don't include…") used to be the main cause. The post-check now sends those back for
  one repair (ADR 0011), and answers with one went from 13-15 of 30 per run to 3-7. What fails
  now is mostly a sentence that has a citation the judge says doesn't support it; 4 of those
  are the opening sentence.
- **One run is noisy.** Three runs of the same 30 qualitative questions gave 36.7%, 30.0% and
  20.0%; with the ADR 0011 post-check, four runs gave 43.3%, 40.0%, 40.0% and 30.0% (this
  ADR 0011 baseline was the 30.0%). Per question, 9 pass more often, 3 less, 18 the same:
  probably a real gain of a few points, not a proven one. With ADR 0012 (narrower citations
  and `read_section`), four runs gave 46.7%, 30.0%, 36.7% and 43.3% (this baseline): no
  measurable change, under a stricter grade. A change to the agent needs several runs before it can claim a small gain; an
  opening-sentence prompt rule looked like +10 points on one run, averaged +5.6 over three
  (within that swing), and didn't reduce the uncited opening sentences it targeted
  ([ADR 0010](docs/adr/0010-judge-sees-citation-labels.md)).
  The section miss is PNC's acquisition-risk question, which also missed in an earlier run.
- **The judge was checked against a person.** On 20 answers labeled by hand, the first judge agreed
  on correct and complete but was far stricter on grounded (it passed 7 where the human passed 19),
  because it ignored a citation placed at the end of a bullet or on a list's lead-in. The judge now
  sees which citations cover each sentence (ADR 0009), and each citation's label (filing, date,
  period, section) and a computed value's inputs (ADR 0010); before that it flagged "Micron's
  fiscal 2025 10-K (filed 2025-10-03) says…" because the date wasn't in the passage text. On the
  same 20 answers, pass/fail agreement went from 40% to 55% to 70%. Re-judging the 2026-12-03 run's stored
  answers moved qualitative from 30.0% to 36.7%; the earlier move from 6.9% to 30.0% was also a
  fresh agent run with two earlier grader fixes, so not all of it is the judge.
- **The first version of this table said 92.4%.** It passed qualitative answers on the judge's
  scores alone, even when `citation_valid` failed; the part-reviewer caught it. The same answers
  were regraded offline under the stricter rule.
- **The grader is conservative in two places.** Two blind spots were fixed after this run:
  - list numbering ("1.") was checked as a number;
  - a "(In millions)" table didn't support "$51,574 million".

  Both are applied in this run.

### Ablations

Each component was switched off on a fixed, stratified 60-item subset
(`evals/baseline/ablation_ids.txt`):
- 4 numeric items per template, 16 qualitative and 12 refusal items;
- 26 tickers.

The "none" row is the 2026-12-03 baseline run restricted to the same 60 ids. All four runs are
from 2026-12-03, before ADR 0011 and 0012, re-judged with the ADR 0010 judge. Regenerate the table with `scripts/ablation_table.py`.

| Ablation | Overall | Numeric | Qualitative pass | Judge-only pass | Expected section cited | Refusal recall | Refusal precision | Citation valid | p50 latency | $/query |
|---|---|---|---|---|---|---|---|---|---|---|
| none (full system) | 86.7% | 100.0% | 50.0% | 87.5% | 100.0% | 100.0% | 100.0% | 83.3% | 4.75 s | $0.0159 |
| no filing search | 73.3% | 100.0% | 0.0% | 6.2% | 0.0% | 100.0% | 46.2% | 94.1% | 4.04 s | $0.0081 |
| no number post-check | 66.7% | 78.1% | 18.8% | 81.2% | 100.0% | 100.0% | 100.0% | 58.3% | 4.36 s | $0.0125 |
| vector-only retrieval | 83.3% | 100.0% | 37.5% | 62.5% | 93.8% | 100.0% | 100.0% | 81.2% | 4.82 s | $0.0171 |

What each component buys:
- **The number post-check is what keeps numbers cited.** Without it, numeric accuracy falls from
  100% to 78.1%. The numbers were still right, but 7 of 32 headlines ended up in a sentence with
  no marker ("Apple's operating margin for fiscal 2026 was 33.0%." with the `[^1]` one sentence
  later). Citation validity falls 25 points (83.3% → 58.3%).
- **Filing search is what makes qualitative questions answerable at all.** Without it, the agent
  refuses 14 of 16 qualitative questions instead of guessing. "Refuse rather than guess" holds, but
  refusal precision falls to 46%. Citation validity reads 94% only because refused answers are
  left out of that metric; the answered items are mostly numeric, and for those only the
  headline number is checked.
- **Hybrid vs vector-only retrieval: hybrid is ahead here, on a small sample.** Hybrid passed 8
  of 16 qualitative items, vector-only 6, and vector-only missed one expected section. Two items
  are 12.5 points, within the run-to-run swing above, and the earlier run had them tied, so this
  is suggestive, not settled. Part 2
  had them tied on the held-out queries.

### Three failures, and what I'd do about them

1. **Cited sentences the passage doesn't support.** Uncited sentences, often an opening summary
   ("Global Markets had a strong 2025, according to Bank of America's 2025 10-K."), used to be
   the main failure. The post-check now sends every factual sentence without a covering citation
   back for the one repair turn (ADR 0011), which cut answers with one from 13-15 of 30 per run
   to 2-3. What is left is mostly a sentence that has a marker, but the judge says the passage
   doesn't support it; 4 of the baseline's are still the opening summary.
   *Fix:* have the post-check compare a summary sentence with the passages it cites (overlap of
   key terms), and send back the ones that share nothing with them. The judge side is done: it treats a marker at the end of a bullet, or on a list's lead-in,
   as covering the sentences under it (ADR 0009), and it sees each citation's label: filing,
   date, section, and the filing's period of report (ADR 0010). Before that, it scored grounded lower than a human on 17 of 20 answers and
   never higher.
2. **False "it isn't in the excerpt" claims.** Intel's R&D/MG&A answer says the MG&A passage
   "was cut off" and may not mention an offset, but the cited passage states it: "$118 million of
   higher incentive-based cash compensation". TXN's answer says the strategy's second element
   isn't shown, but the passage shows it ("discipline in allocating capital"). These are
   meta-comments that contradict the evidence. They were the largest group of single-sentence
   failures (4 of 13) on 2026-12-03; the post-check now sends them back for repair (ADR 0011),
   and answers with one went from 8-11 of 30 per run to 1-3.
   *Cause, fixed (ADR 0012):* the agent saw the first 1,500 characters of each chunk, but the
   citation covered the whole chunk (median 3,639), and Intel's "$118 million" sat at character
   1,595. A citation now covers only what the agent was shown, and a `read_section` tool reads
   on within the section; the agent used it in 8-9 of 30 qualitative answers.
3. **The eval itself was wrong once.** The first full run failed Oracle's revenue-by-offering
   answer because the hand-written gold said "total revenues grew 8% to about $44.5 billion".
   That is the cloud-and-license subtotal. Total revenue was $52.96B (XBRL), which is what the
   agent said. The key point was fixed and the dataset bumped to `2026-12-01.1` before the
   baseline run. Separately, one judge response (PNC) came back as malformed JSON, so the judge
   now retries once.
   *Fix:* check every number in a hand-written key point against XBRL when the dataset is built,
   the same way the numeric gold is generated.

### CI

- **Every push:** ruff, mypy, migrations and pytest.
- **Smoke eval:** 20 items on the 4-company seed corpus, replaying recorded model responses
  (`evals/recordings/smoke.json`), so it needs no API key.
- **Gate:** the build fails if any smoke metric drops below `evals/baseline/thresholds.json`
  (`smoke@seed`: 90% overall, 100% numeric).
- **What replay protects:**
  - the recording stores a fingerprint of the agent's system prompt and tool definitions, so a
    prompt-only change fails replay loudly instead of passing unchanged;
  - the seed corpus pins its own prices, so refreshing `data/prices.csv` can't break CI.
- **Full eval:** `.github/workflows/evals.yml` runs it manually, with a key and a `--budget` cap.
  It reports scores and fails only if the run itself fails. It isn't gated, because a live run is
  stochastic and the thresholds are exact replay values.

## Part 6: The product (API, web UI, Docker, deploy)

- **API** (`analyst/api/`, FastAPI; `uv run python -m analyst.api`, OpenAPI docs at `/docs`):
  - `POST /ask` streams Server-Sent Events: each model call and tool step as it happens, then
    the full answer with its citations;
  - `POST /workflows/{comps|tearsheet|earnings}` starts a run in the background;
    `GET /workflows/{id}` gives its status, cost and download links;
  - `GET /citations/resolve` returns the exact cited text, the text around it, whether its
    sha256 still matches, and the sec.gov links;
  - `GET /companies`, `/runs`, `/admin/stats`, `/admin/traces` and `/health`.
- **Guards:**
  - an `X-API-Key` header (keys in `API_KEYS`; only a sha256 prefix is ever logged);
  - per-key limits on requests per minute and on model calls per hour;
  - a daily $ cap on model spend (`DAILY_SPEND_CAP_USD`), summed from the stored runs.
- **Observability:**
  - every request gets an id (`X-Request-ID`) and one JSON log line;
  - each request is stored as an OpenTelemetry-style trace in Postgres: a root span, plus a
    span per model call and tool call for `/ask`. A workflow run gets its own trace (same
    request id) with a span per step;
  - the Admin page shows queries per day, p50/p95 latency, spend against the cap, the eval
    baseline, and a waterfall for any trace.
- **Web UI** (`web/`, React + Vite + TypeScript + Tailwind), four views:
  - **Ask:** live agent steps, then the answer with clickable footnotes. A side panel shows the
    highlighted passage, the XBRL fact, or a computation with the facts behind it.
  - **Workflows:** pick comps, tearsheet or earnings and a company, then download the outputs.
  - **History:** every question and workflow, with cost and latency.
  - **Admin:** the usage, latency, spend and trace views above.
- **Packaging:**
  - a multi-stage `Dockerfile` (UI build, then the API; about 1.5 GB);
  - BGE embeddings run on onnxruntime instead of torch, with identical vectors (ADR 0008);
  - the container uses about 140 MB idle and 310 MB after a question;
  - on an empty database it migrates and loads the 4-company seed corpus in about 4 seconds,
    using pre-computed vectors.
- **Deploy:** a Render Blueprint (`render.yaml`): a $7 web service and a $6 Postgres, about
  $13/month before model spend. Steps, env vars and costs: [docs/DEPLOY.md](docs/DEPLOY.md).
- **CI:** the Docker job builds the image, loads the seed corpus and starts it in replay mode
  (the recorded smoke-eval model responses: no key, no cost). A Playwright test then asks a
  question, checks the answer has citations, and opens one to see the verified, highlighted
  passage.
