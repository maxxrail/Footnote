# 0007. CI eval gate: replay a recorded live run on a fixed seed corpus

- Status: accepted
- Date: 2026-12-01
- Part: 5

## Context

The spec wants a smoke eval in CI that:
- fails the build if accuracy drops below the committed baseline;
- needs no API key.

The agent's answers depend on two things, the model's responses and the tools' results:
- CI starts from an empty Postgres;
- the full 25-company corpus is 918 MB of raw SEC data, and its embeddings take ~30 min with BGE.

## Options

1. **Live smoke eval in CI with a key.** It's real, but it costs money on every push, it's
   stochastic (the Part 3 live check went 4/5 → 5/5 → 4/5 across runs with no code change), and
   it can't run on forks.
2. **A scripted fake LLM.** It's deterministic, but it only tests the grader, never a real answer.
3. **Record a live run once and replay it.** The model calls and the judge scores are saved per
   item. In CI they're replayed against a small seed corpus (4 companies, committed, 914 KB gz,
   hash embedder), so the tools return exactly what they returned during recording.

## Decision

Option 3.
- **Setup:** the recording was made on a fresh `analyst_seed` database loaded with
  `python -m analyst.evals.seed --embedder hash`, the same command CI runs.
- **Replay is exact:**
  - the live run and an offline replay with an invalid API key gave identical summaries (90.0%
    overall, numeric 100%, citation valid 86.7%);
  - a run that asks for more model calls than were recorded raises `ReplayExhausted`, so a
    behaviour change can't pass silently.
- **Thresholds** (`evals/baseline/thresholds.json`) are keyed by dataset and corpus (`smoke@seed`),
  because the same items score differently on the full corpus. Replay is deterministic, so the
  floors are set to the recorded values exactly.
- **Cost:** recording took $0.28. The first attempt recorded against the full corpus ($0.29) and
  could not be replayed on the seed corpus, so it was discarded.

## Consequences

- **Prompt changes:** any change to the agent's prompts or tools changes what the model would
  say, so the recording goes stale.
  - The first version relied on `ReplayExhausted` or a score drop to notice, but a prompt-only
    change replays identically (part-reviewer finding).
  - The recording now stores `agent_sha256`: a hash of the system prompt and tool definitions
    sent with each call. Replay raises `ReplayMismatch` when the agent sends anything else.
  - The existing recording was stamped by replaying it once. All 20 items sent one fingerprint,
    and nothing under `analyst/agent/prompts` or `tools.py` had changed since it was recorded.
  - Re-record with `--record evals/recordings/smoke.json` on a seed-only database (~$0.30), and
    update the thresholds in the same commit.
- **Judge prompt changes are not fingerprinted.** Judge scores replay as recorded. A change to
  `judge_prompt()` (as when list numbering started being blanked) doesn't invalidate the
  recording, and the replayed scores describe the old prompt. Re-record after changing the
  judge.
- **Prices:** the seed corpus pins its own `prices.csv` (the 4 seed tickers' closes to
  2026-11-23), so refreshing `data/prices.csv` doesn't change what the tools return on the seed
  corpus. The full-corpus EV/Revenue gold in `numeric.jsonl` still depends on the prices at build
  time: refresh prices, then rebuild the gold.
- **What the gate catches:** regressions in the graders, tools, retrieval, metrics and post-check
  (the deterministic code). It cannot catch a model regression; that needs the manual live run
  (`evals.yml`).
- **Coverage:** the seed corpus has 4 companies, so the smoke set only uses those.
