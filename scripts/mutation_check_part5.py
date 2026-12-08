"""Mutation checks for Part 5: break each eval guarantee once, confirm a test fails, restore.

    uv run python scripts/mutation_check_part5.py

Files are restored byte-for-byte even if a test run crashes. A mutation whose tests don't
run stops the script instead of counting as caught. Run it alone: it edits source files.
"""

import pathlib
import subprocess
import sys

GR = "analyst/evals/graders.py"
COV = "analyst/agent/coverage.py"
RUN = "analyst/evals/run.py"
REPLAY = "analyst/evals/replay.py"
SEED = "analyst/evals/seed.py"
POST = "analyst/agent/postcheck.py"
HL = "analyst/evals/human_labels.py"
T_G = "tests/test_graders.py::"
T_R = "tests/test_eval_run.py::"
T_S = "tests/test_eval_seed.py::"
T_P = "tests/test_postcheck.py::"
T_H = "tests/test_human_labels.py::"

MUTS = [
    # -- graders ---------------------------------------------------------------------------
    (
        "numeric tolerance is 0.5% (5%)",
        GR,
        'REL_TOL = Decimal("0.005")',
        'REL_TOL = Decimal("0.05")',
        [T_G + "test_numeric_match_within_half_a_percent_even_if_written_precisely"],
    ),
    (
        "numeric sign must agree (ignored)",
        GR,
        "    if n.sign and exp != 0 and (exp > 0) != (n.sign > 0):",
        "    if False:",
        [T_G + "test_numeric_match"],
    ),
    (
        "the headline is the first number of the expected kind (any first number)",
        GR,
        '    if unit == "ratio":\n        return n.kind == "pct"',
        '    if unit == "ratio":\n        return True',
        [T_G + "test_numeric_match"],
    ),
    (
        "a fact citation must match the DB value (any value)",
        GR,
        "        and row.value == Decimal(f.value)\n",
        "",
        [T_G + "test_tampered_fact_does_not_resolve"],
    ),
    (
        "the headline must be in its cited source (not checked)",
        GR,
        "        if head is not None and head.raw in unsupported_numbers:",
        "        if False:",
        [T_G + "test_headline_cited_to_the_wrong_fact_fails"],
    ),
    (
        "the judge's unsupported sentences fail the citation check (ignored)",
        GR,
        "    if unsupported:",
        "    if False:",
        [T_G + "test_filing_span_supports_text_and_numbers"],
    ),
    (
        "refusal is correct only if it matches the item (always correct)",
        GR,
        "    ok = answer.refused == should",
        "    ok = True",
        [T_G + "test_refusal_correct"],
    ),
    # -- runner ----------------------------------------------------------------------------
    (
        "items about companies not loaded are skipped (run anyway)",
        RUN,
        '    return f"not in the loaded corpus: {missing}" if missing else None',
        "    return None",
        [T_R + "test_runner_grades_every_category"],
    ),
    (
        "the budget stops new items (no cap)",
        RUN,
        "        if reason is None and not spend.unknown and spend.total >= cfg.budget:",
        "        if False:",
        [T_R + "test_budget_stops_new_items"],
    ),
    (
        "an account-level API error stops the run (keeps calling)",
        RUN,
        "            if is_fatal(exc):",
        "            if False:",
        [T_R + "test_an_account_level_api_error_stops_the_run"],
    ),
    (
        "the gate fails below a threshold (never)",
        RUN,
        "        if got is None or got < floor:",
        "        if False:",
        [T_R + "test_gate"],
    ),
    (
        "replay raises when the recording runs out (returns nothing)",
        REPLAY,
        '            raise ReplayExhausted(f"{self.item_id}: no more recorded model responses")',
        "            return None",
        [T_R + "test_record_then_replay_reproduces_the_run"],
    ),
    (
        "the no-search ablation removes the tool (kept)",
        "analyst/agent/tools.py",
        'frozenset() if self.search_enabled else frozenset({"search_filings"})',
        "frozenset()",
        [T_R + "test_ablations_change_what_the_agent_gets"],
    ),
    (
        "the no-postcheck ablation skips the number check (still checks)",
        "analyst/agent/loop.py",
        "        if not check_numbers:  # eval ablation: accept the first answer as given",
        "        if False:",
        [T_R + "test_ablations_change_what_the_agent_gets"],
    ),
    # -- part-reviewer findings (2026-12-01) ---------------------------------------------------
    (
        "a judged answer also needs valid citations (judge alone)",
        RUN,
        '    r.passed = _component_pass(r) and (r.citation is None or bool(r.citation["passed"]))',
        "    r.passed = _component_pass(r)",
        [T_R + "test_judged_answers_also_need_valid_citations"],
    ),
    (
        "list numbering is not checked as a number (not blanked)",
        COV,
        "    blanked = blank_list_numbers(text)",
        "    blanked = text",
        [T_G + "test_list_numbers_are_not_checked_as_numbers"],
    ),
    (
        "money needs 2+ significant digits to use rounding (any rounding)",
        GR,
        "    tol = n.tol if not money or _significant_digits(n.raw) >= 2 else Decimal(0)",
        "    tol = n.tol",
        [T_G + "test_numeric_match"],
    ),
    (
        "a loss is not a positive value (ignored)",
        GR,
        "    if not n.sign and exp > 0 and _LOSS_BEFORE.search(before):",
        "    if False:",
        [T_G + "test_numeric_match"],
    ),
    (
        "a scaled number needs the span's own 'in millions' (any scale)",
        GR,
        '    if word is None or not re.search(rf"\\bin {word}\\b", text, re.IGNORECASE):',
        "    if word is None:",
        [T_G + "test_a_span_in_millions_supports_the_scaled_number"],
    ),
    (
        "a refusal that states a figure must cite it (any refusal passes)",
        GR,
        "    if answer.refused and not cites and not has_numbers(answer.text):",
        "    if answer.refused and not cites:",
        [T_G + "test_no_citations_fails_but_a_bare_refusal_passes"],
    ),
    (
        "replay rejects a changed prompt or tools (no check)",
        REPLAY,
        "        if self.fingerprint != agent_fingerprint(system, tools):",
        "        if False:",
        [T_R + "test_record_then_replay_reproduces_the_run"],
    ),
    (
        "a recording stores the agent fingerprint (not stored)",
        REPLAY,
        '        self.recording.meta["agent_sha256"] = agent_fingerprint(system, tools)\n',
        "",
        [T_R + "test_record_then_replay_reproduces_the_run"],
    ),
    (
        "the seed corpus uses its pinned prices (data/prices.csv)",
        RUN,
        '    return SEED_PRICES if corpus == "seed" else get_settings().prices_csv',
        "    return get_settings().prices_csv",
        [T_R + "test_the_seed_corpus_pins_its_own_prices"],
    ),
    (
        "the judge retries once on malformed output (no retry)",
        GR,
        "        for attempt in (1, 2):",
        "        for attempt in (2,):",
        [T_G + "test_judge_retries_once_and_charges_the_lost_attempt"],
    ),
    (
        "regrade keeps stored citation grades it can't recompute (recomputes from nothing)",
        RUN,
        "    if not have_cites:",
        "    if False:",
        [T_R + "test_regrade_reapplies_the_graders_without_model_calls"],
    ),
    # -- seed and splitting ------------------------------------------------------------------
    (
        "the seed is idempotent (re-stores every filing)",
        SEED,
        '            if existing is not None and existing.source_sha256 == f["source_sha256"]:',
        "            if False:",
        [T_S + "test_seed_loads_corpus_offline_and_is_idempotent"],
    ),
    (
        "abbreviations don't end a sentence (split at 'U.S.')",
        POST,
        r'    r"(?<!\bU\.S\.)(?<!\bInc\.)(?<!\bCorp\.)(?<!\bCo\.)(?<!\bNo\.)"',
        '    r""',
        [T_P + "test_abbreviations_do_not_end_a_sentence"],
    ),
    # -- judge coverage (human-label follow-up) --------------------------------------------
    (
        "an unmarked sentence takes its line's marker (not)",
        COV,
        "        if after or before:",
        "        if False:",
        [T_G + "test_covering_refs_inherit_within_a_line_and_from_a_lead_in"],
    ),
    (
        "a list item takes its lead-in's marker (not)",
        COV,
        "            if last and _LEAD_IN.search(sents[last[0]][0]):",
        "            if False:",
        [T_G + "test_covering_refs_inherit_within_a_line_and_from_a_lead_in"],
    ),
    (
        "a lead-in must end with a colon (any line above)",
        COV,
        "            if last and _LEAD_IN.search(sents[last[0]][0]):",
        "            if last:",
        [T_G + "test_covering_refs_do_not_reach_past_their_own_list"],
    ),
    (
        "a blank line ends a list: no inheriting from an earlier one (crosses)",
        COV,
        "        if crossed_blank or k[0] != kind:",
        "        if False:",
        [T_G + "test_covering_refs_do_not_reach_past_their_own_list"],
    ),
    (
        "a bold sentence is a claim, not a heading (heading)",
        COV,
        r"|\*\*[^*]*[^*.!?]\*\*|",
        r"|\*\*[^*]*\*\*|",
        [T_G + "test_covering_refs_do_not_reach_past_their_own_list"],
    ),
    (
        "rejudge reads a filing citation's span from the DB (uses the stored string)",
        HL,
        "        if not m:",
        "        if True:",
        [T_G + "test_rejudge_passages_read_filing_spans_like_the_live_judge"],
    ),
    (
        "table header rows make no claim (they do)",
        COV,
        "        if _TABLE_RULE.match(lines[ln]) or (",
        "        if False and (",
        [T_G + "test_covering_refs_tables_headings_and_list_introducers"],
    ),
    (
        "the judge sees covering markers (own markers only)",
        GR,
        "    for i, (sent, refs, how) in enumerate(covering_refs(text), 1):",
        "    for i, (sent, refs, how) in enumerate("
        '[(a, b, "own") for a, b in sentences(text)], 1):',
        [T_G + "test_judge_sees_key_points_sentences_and_cited_text"],
    ),
    (
        "rejudge keeps the first judge's scores once (overwrites them)",
        HL,
        '        r.setdefault("judge_v1", r["judge"])',
        '        r["judge_v1"] = r["judge"]',
        [T_H + "test_rejudge_keeps_the_first_judge_and_uses_the_current_prompt"],
    ),
    (
        "the judge sees a filing passage without its label (ADR 0010)",
        GR,
        '        return f"[{label}] {text}"',
        "        return text",
        [T_G + "test_judge_passages_carry_the_filing_label_and_computed_inputs"],
    ),
    (
        "the filing label drops the period of report",
        GR,
        '    when = f" for the period ended {period}" if period else ""',
        '    when = ""',
        [T_G + "test_judge_passages_carry_the_filing_label_and_computed_inputs"],
    ),
    (
        "a computed passage drops its inputs",
        GR,
        '    inputs = "; ".join(f"{i.label} = {i.value}" for i in c.inputs)',
        '    inputs = ""',
        [T_G + "test_judge_passages_carry_the_filing_label_and_computed_inputs"],
    ),
    (
        "rejudge's passages lose the label the live judge sees",
        HL,
        '        out.append(f"[{label}] {span}")',
        "        out.append(span)",
        [T_G + "test_rejudge_passages_read_filing_spans_like_the_live_judge"],
    ),
    (
        "--rejudge silently keeps the stored judge scores",
        RUN,
        "    new, judge_cost = grade(item, answer, judge or StoredJudge(r.judge), session_factory)",
        "    new, judge_cost = grade(item, answer, StoredJudge(r.judge), session_factory)",
        [T_R + "test_rejudge_scores_stored_answers_with_a_live_judge_only"],
    ),
    (
        "--rejudge judges an old run against no passages",
        RUN,
        "    if judge is not None and not have_cites:",
        "    if False:",
        [T_R + "test_rejudge_keeps_stored_scores_when_it_cannot_judge_fairly"],
    ),
    (
        "one failed judge call loses the whole re-judge",
        RUN,
        "        if judge is None:",
        "        if True:",
        [T_R + "test_rejudge_keeps_stored_scores_when_it_cannot_judge_fairly"],
    ),
    (
        "rejudge reads a span past the text's end",
        HL,
        "0 <= a < b <= len(text)",
        "0 <= a < b",
        [T_G + "test_rejudge_passages_read_filing_spans_like_the_live_judge"],
    ),
    (
        "runs started together get their own directories (they share one)",
        RUN,
        "            run_dir.mkdir()",
        "            run_dir.mkdir(exist_ok=True)",
        [T_R + "test_runs_finishing_in_the_same_second_get_their_own_directories"],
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
