"""Mutation checks for Part 6: break each API guarantee once, confirm a test fails, restore.

    uv run python scripts/mutation_check_part6.py

Files are restored byte-for-byte even if a test run crashes. A mutation whose tests don't
run stops the script instead of counting as caught. Run it alone: it edits source files.
"""

import pathlib
import subprocess
import sys

APP = "analyst/api/app.py"
SEC = "analyst/api/security.py"
OBS = "analyst/api/obs.py"
LOOP = "analyst/agent/loop.py"
EMB = "analyst/retrieval/embed.py"
CFG = "analyst/config.py"
T = "tests/test_api.py::"
T_SEED = "tests/test_eval_seed.py::"
T_CFG = "tests/test_config.py::"

MUTS = [
    (
        "a wrong or missing API key is rejected (accepted)",
        APP,
        "            if kid is None:\n                raise HTTPException(401,",
        "            if False:\n                raise HTTPException(401,",
        [T + "test_api_key_is_required_and_checked"],
    ),
    (
        "keys compare in full (any key that is a prefix of a real one matches)",
        SEC,
        '        if hmac.compare_digest(presented.encode("utf-8"), k.encode("utf-8")):',
        "        if k.startswith(presented):",
        [T + "test_match_key_and_rate_limiter"],
    ),
    (
        "the per-key request limit applies (never)",
        APP,
        "        wait = general.hit(kid)\n",
        "        wait = None\n",
        [T + "test_rate_limit_returns_429_with_retry_after"],
    ),
    (
        "the rate-limit window slides (old requests never expire)",
        SEC,
        "            while q and q[0] <= now - self.window:",
        "            while False:",
        [T + "test_match_key_and_rate_limiter"],
    ),
    (
        "the hourly model-call limit applies (never)",
        APP,
        "        wait = model_calls.hit(kid)\n",
        "        wait = None\n",
        [T + "test_model_calls_have_an_hourly_limit_per_key"],
    ),
    (
        "the daily spend cap blocks model calls (never)",
        APP,
        "            if spent >= Decimal(str(settings.daily_spend_cap_usd)):",
        "            if False:",
        [T + "test_daily_spend_cap_blocks_model_calls"],
    ),
    (
        "the spend cap counts only today's spend (all time)",
        APP,
        "                select(func.coalesce(func.sum(AskRun.cost_usd), 0)).where(\n"
        "                    AskRun.created_at >= since\n                )",
        "                select(func.coalesce(func.sum(AskRun.cost_usd), 0))",
        [T + "test_daily_spend_cap_blocks_model_calls"],
    ),
    (
        "downloads only serve files the run recorded (any path under the output dir)",
        APP,
        "        match = [f for f in files if f.name == name]",
        "        match = [f for f in files] or [settings.output_dir / name]",
        [T + "test_comps_workflow_runs_in_the_background_and_serves_its_file"],
    ),
    (
        "citation resolve returns the exact span (off by one)",
        APP,
        "            cited = window[lead : lead + (char_end - char_start)]",
        "            cited = window[lead + 1 : lead + 1 + (char_end - char_start)]",
        [T + "test_resolve_a_filing_citation_gives_exact_text_context_and_sec_url"],
    ),
    (
        "citation resolve checks the hash (always verified)",
        APP,
        '            "verified": None if text_sha256 is None else text_hash(cited) == text_sha256,',
        '            "verified": None if text_sha256 is None else True,',
        [T + "test_resolve_a_filing_citation_gives_exact_text_context_and_sec_url"],
    ),
    (
        "unsafe client request ids are replaced (echoed as given)",
        OBS,
        "    return incoming if incoming and _SAFE_ID.match(incoming) else uuid.uuid4().hex",
        "    return incoming if incoming else uuid.uuid4().hex",
        [T + "test_request_id_is_echoed_or_made"],
    ),
    (
        "API requests are stored as traces (never)",
        APP,
        "                isinstance(matched, APIRoute)\n",
        "                False\n",
        [T + "test_ask_is_traced_with_llm_and_tool_spans"],
    ),
    (
        "the agent streams each tool step (silently)",
        LOOP,
        "            emit(record)\n",
        "",
        [T + "test_ask_streams_steps_then_a_cited_answer_and_stores_the_run"],
    ),
    (
        "runs a restart interrupted are marked failed (left running)",
        APP,
        'WorkflowRun.status.in_(["queued", "running"])',
        'WorkflowRun.status.in_(["queued"])',
        [T + "test_startup_fails_runs_a_restart_interrupted"],
    ),
    (
        "pre-computed vectors are used only for the same text (any text)",
        EMB,
        "            if k in self.vectors:",
        "            if self.vectors:",
        [T_SEED + "test_precomputed_embedder_uses_stored_vectors_and_falls_back"],
    ),
    (
        "postgres:// URLs are rewritten for psycopg 3 (left as given)",
        CFG,
        '        for prefix in ("postgres://", "postgresql://"):',
        "        for prefix in ():",
        [T_CFG + "test_database_url_always_uses_psycopg3"],
    ),
    # -- part-reviewer fixes ---------------------------------------------------------------
    (
        "an unpriced model's calls count toward the cap (stored as no cost)",
        APP,
        "            cost = known if known is not None else spent[0]",
        "            cost = known",
        [T + "test_an_unpriced_model_still_counts_toward_the_spend_cap"],
    ),
    (
        "a failed run's paid calls are counted (not counted)",
        APP,
        "                spent[0] += capped_cost_usd(",
        "                spent[0] += 0 * capped_cost_usd(",
        [T + "test_a_failed_run_still_records_what_it_spent"],
    ),
    (
        "workflow runs store their own trace (never)",
        APP,
        "            store_workflow_trace(rid, kid, wtype, result)",
        "            pass",
        [T + "test_workflow_runs_get_their_own_trace"],
    ),
    (
        "401s are not stored as traces (stored)",
        APP,
        "                and status != 401\n",
        "",
        [T + "test_401s_and_status_polls_are_not_stored_as_traces"],
    ),
    (
        "old traces are deleted at startup (kept forever)",
        APP,
        "                s.execute(delete(RequestTrace).where(RequestTrace.created_at < cutoff))",
        "                pass",
        [T + "test_startup_deletes_old_traces"],
    ),
    (
        "replay refuses a corpus it wasn't recorded on (any corpus)",
        "analyst/api/services.py",
        "    if tickers != set(TICKERS) or models != {HashEmbedder.name}:",
        "    if False:",
        [T + "test_replay_mode_refuses_a_corpus_it_was_not_recorded_on"],
    ),
    (
        "anthropic mode refuses a model with no price (accepted)",
        "analyst/api/services.py",
        "        if settings.anthropic_model not in PRICES:",
        "        if False:",
        [T + "test_anthropic_mode_refuses_an_unpriced_model"],
    ),
    (
        "the ONNX embedder pools the CLS token (mean of all tokens)",
        EMB,
        "                cls = hidden[:, 0, :]",
        "                cls = hidden.mean(axis=1)",
        [T_SEED + "test_onnx_embedder_pools_the_cls_token_and_normalises"],
    ),
]

missed = 0
for name, path, old, new, tests in MUTS:
    p = pathlib.Path(path)
    raw = p.read_bytes()
    text = raw.decode().replace("\r\n", "\n")
    n = text.count(old)
    assert n == 1, (name, n)
    p.write_bytes(text.replace(old, new).encode())
    try:
        r = subprocess.run(
            ["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", *tests],
            capture_output=True,
            text=True,
        )
        last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
        if "no tests ran" in last or "not found" in last or " error" in last:
            raise SystemExit(f"mutation {name!r}: its tests did not run: {last}")
        caught = r.returncode != 0
        missed += not caught
        print(f"{'CAUGHT' if caught else 'MISSED'} | {name} | {last}", flush=True)
    finally:
        p.write_bytes(raw)
print(f"\n{len(MUTS) - missed}/{len(MUTS)} caught")
sys.exit(1 if missed else 0)
