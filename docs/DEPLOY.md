# Deploying Footnote

The deploy is a Render Blueprint (`render.yaml`) with two parts:
- a Docker web service: the API plus the built UI, from this repo's `Dockerfile`;
- a managed Postgres 16. pgvector is enabled by the first migration
  (`CREATE EXTENSION IF NOT EXISTS vector`).

On first start the container:
1. runs the migrations;
2. sees an empty database and loads the 4-company seed corpus (AAPL, MSFT, NVDA, JPM) from
   committed fixtures, with no SEC calls and pre-computed embeddings, in a few seconds.

## Steps (about 15 minutes, once)

1. **Merge** the Part 6 PR, so `render.yaml` is on `main`.
2. **Create a Render account** at render.com and connect your GitHub account. A payment
   method is needed for the paid plans below.
3. **Create the Blueprint:** Render dashboard > **New** > **Blueprint** > pick `maxxrail/Footnote`,
   branch `main`. Render reads `render.yaml` and asks for the values marked `sync: false`:
   - `ANTHROPIC_API_KEY`: your key. It is stored in Render only; never commit it.
   - `SEC_USER_AGENT`: e.g. `Maxx Railton you@example.com`. It is only used if you run an
     ingest from the Render shell.
4. **Apply.** The first build takes about 5–8 minutes (UI build, Python install, model
   download). Watch the logs for `seeded` and then `Uvicorn running`.
5. **Get the access key:** open the `footnote` service > **Environment** > `API_KEYS`. Render
   generated a random value.
6. **Open** `https://<your-service>.onrender.com/?key=<that value>`. The UI stores the key in
   the browser and removes it from the address bar. This is the link to put in an application.
   The plain URL without `?key=` asks visitors for a key.
   - A generated key can contain `+`. The UI accepts it pasted as-is: a `+` read back as a
     space is turned back into `+`.
   - Everyone with the link shares one key. They share its rate limits, and they see the
     same History and Admin pages, including each other's questions.
   - The key also appears in Render's request logs and in browser history for that first
     visit.
   - For separate people, put more keys in `API_KEYS` (comma-separated), one per link. They
     still see one shared history.
7. **Tell Claude Code the URL.** It runs the Playwright smoke test against it
   (`E2E_BASE_URL=... E2E_API_KEY=... npx playwright test` in `web/`) and puts the link in the
   README.

Deploys are manual (`autoDeploy: false`), so a push to `main` doesn't rebuild. Use
**Manual Deploy** > **Deploy latest commit**.

### Optional: all 25 companies instead of the 4-company seed

The deployed database starts with the seed corpus. To load the full corpus you already have
locally (about 820 MB in Postgres):
1. Add your IP to the database's **Access Control** (`ipAllowList`).
2. Copy the **External Database URL** from the database page. It is a secret: keep it out of
   files and chat.
3. In PowerShell:

```powershell
docker exec footnote-db-1 pg_dump -U analyst -d analyst -Fc --no-owner -f /tmp/full.dump
docker cp footnote-db-1:/tmp/full.dump .\full.dump
$env:RENDER_DB = "<external database URL>"
docker run --rm -v "${PWD}:/w" pgvector/pgvector:pg16 pg_restore --clean --if-exists --no-owner -d $env:RENDER_DB /w/full.dump
Remove-Item .\full.dump; Remove-Item Env:RENDER_DB
```

Then restart the service, and remove your IP from the allow list. Storage goes to about 2 GB
(+$0.60/month). The `basic-256mb` database has little RAM for an 820 MB database, so the
first searches will be slower; `basic-1gb` ($19/month) is the comfortable size for it.

## Environment variables

| Variable | Default | What it does |
|---|---|---|
| `DATABASE_URL` | local `:5433` | Postgres URL. `postgres://` and `postgresql://` are rewritten to psycopg 3. Render fills it from the database. |
| `ANTHROPIC_API_KEY` | none | The model key. Without it, `/ask` and the tearsheet and earnings workflows return 503; comps, citations and history still work. |
| `ANTHROPIC_MODEL` | `claude-sonnet-5-5` | The agent model. |
| `AGENT_EFFORT` | `medium` | Effort for the agent's tool loop. |
| `API_KEYS` | empty | Comma-separated access keys. The API takes them as `X-API-Key`; the UI picks one up from a `?key=` link. **Empty means no auth** (local use only); the app logs a warning. |
| `DAILY_SPEND_CAP_USD` | `5` (Render: `3`) | Once today's (UTC) model spend on asks and workflows reaches this, model calls get 429 until midnight UTC. |
| `MODEL_CALLS_PER_HOUR` | `30` (Render: `20`) | Questions plus LLM workflows per key per hour. |
| `RATE_LIMIT_PER_MINUTE` | `60` | All requests per key (or per IP without auth) per minute. |
| `LLM_MODE` | `anthropic` | `replay` answers only the 20 recorded smoke-eval questions, with no key. It is for CI: the server refuses to start unless the DB is the hash-embedded 4-company seed the recording was made on. |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1` (Render: `*`) | Proxies whose `X-Forwarded-For` is trusted for the client IP (used for per-IP limits when there are no keys). |
| `PRICES_PATH` | `data/prices.csv` | Daily closes for market cap and EV. |
| `LOG_JSON` | `true` | One JSON object per log line, with the request id. |
| `SEC_USER_AGENT` | none | Needed only for a live EDGAR ingest. |
| `TRACE_RETENTION_DAYS` | `30` | Request traces older than this are deleted at startup. |
| `PORT` | `8000` | Set by Render. |

## Monthly cost

| Item | Plan | $/month |
|---|---|---|
| Web service (512 MB, 0.5 CPU) | Render `starter` | 7.00 |
| Postgres (256 MB RAM) | Render `basic-256mb` | 6.00 |
| Postgres storage (1 GB is plenty for the seed corpus) | $0.30/GB | 0.30 |
| **Hosting** | | **13.30** |
| Model spend: the eval average was $0.014 a question, and the demo questions above cost $0.04–0.08 | about 100 questions | about 2–8 |
| Model spend, worst case: the daily cap is $3 | 30 × $3 | at most 90 |

Prices are Render's published prices as of 2026-12 (render.com/pricing). The spend cap is
the real guard against a leaked link: at the default $3/day the worst case is $90/month, and a
model-call limit of 20/hour per key slows anyone using one key. To shut off model spend at
once, set `DAILY_SPEND_CAP_USD=0`, or rotate `API_KEYS` (Render > Environment > generate).

## Operating notes

- **Workflow files are ephemeral.** Render's disk is wiped on every deploy or restart. The run
  rows (status, cost, summary) stay in Postgres, but the downloads vanish. Attach a Render Disk
  at `/app/output` ($0.25/GB) if they need to last.
- **Local compose binds to 127.0.0.1.** With no `API_KEYS` the API is open, and `.env` holds a
  model key, so the app port is not exposed to the network.
- **One instance.** Rate limits live in memory, per process (ADR 0008). Scaling out needs a
  shared store, such as Postgres or Redis.
- **Interrupted runs:** a workflow still running when the service restarts is marked failed at
  the next start.
- **Logs:** Render > `footnote` > Logs. Each line is JSON; filter by `request_id` to follow one
  request. The same id is on the response (`X-Request-ID`) and in the Admin page's traces.

## Demo GIF

The README GIF is a Playwright recording of one live question (about $0.04), converted with
ffmpeg:

```powershell
cd web; node scripts/record_demo.mjs http://localhost:8000 ..\output\video "What was Microsoft's revenue growth in its latest fiscal year, and what does the MD&A say drove it?"
ffmpeg -i ..\output\video\<file>.webm -vf "setpts=PTS/1.4,fps=5,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=48:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" ..\docs\img\demo.gif
```
