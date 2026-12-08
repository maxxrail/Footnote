# ruff: noqa: E501 (mutations quote source lines verbatim)
"""Mutation checks for Part 3: break each guarantee once, confirm a test fails, restore.

    uv run python scripts/mutation_check_part3.py

Files are restored byte-for-byte even if a test run crashes.
"""

import pathlib
import subprocess
import sys

FIN = "analyst/metrics/finance.py"
COMP = "analyst/metrics/computed.py"
STATS = "analyst/metrics/stats.py"
PRICES = "analyst/metrics/prices.py"
POST = "analyst/agent/postcheck.py"
LOOP = "analyst/agent/loop.py"
TOOLS = "analyst/agent/tools.py"
COV = "analyst/agent/coverage.py"
LLM = "analyst/llm/client.py"
T_M = "tests/test_metrics_finance.py::"
T_P = "tests/test_postcheck.py::"
T_A = "tests/test_agent.py::"
T_C = "tests/test_coverage.py::"

MUTS = [
    # -- metrics --------------------------------------------------------------------------
    (
        "growth refuses a zero base (only negatives refused)",
        FIN,
        "if prior.value <= ZERO:",
        "if prior.value < ZERO:",
        [T_M + "test_growth_refuses_non_positive_base_and_missing"],
    ),
    (
        "CAGR formula (drop the 1/years root)",
        FIN,
        "** (ONE / Decimal(years)) - ONE",
        "- ONE",
        [T_M + "test_cagr_hand_computed"],
    ),
    (
        "LTM needs contiguous quarters (skip the gap check)",
        FIN,
        "if not 0 < gap <= MAX_QUARTER_GAP_DAYS:",
        "if False:",
        [T_M + "test_ltm_refuses_too_few_gaps_and_wrong_span"],
    ),
    (
        "EV = mkt cap + debt - cash (add cash)",
        FIN,
        "value = mkt_cap.value + debt.value - cash.value",
        "value = mkt_cap.value + debt.value + cash.value",
        [T_M + "test_market_cap_ev_and_multiples_hand_computed"],
    ),
    (
        "P/E is None for negative earnings (no guard)",
        FIN,
        "    if denominator.value <= ZERO:\n",
        "    if False:\n",
        [T_M + "test_negative_earnings_pe_is_none"],
    ),
    (
        "quartiles interpolate like QUARTILE.INC (take lower rank)",
        STATS,
        "(sorted_values[lo + 1] - sorted_values[lo]) * frac",
        "(sorted_values[lo + 1] - sorted_values[lo]) * 0",
        [T_M + "test_quantiles_match_excel_quartile_inc"],
    ),
    (
        "peer stats name the excluded peers (silent)",
        STATS,
        'f"excluded (no value): {',
        'f"{',
        [T_M + "test_peer_median_skips_missing_and_says_so"],
    ),
    (
        "Computed lineage lists its facts (empty)",
        COMP,
        "        return tuple(seen)",
        "        return ()",
        [T_M + "test_fact_ids_deduplicated_in_order", T_A + "test_compute_growth_cagr_margins"],
    ),
    (
        "bad price rows raise (skip them)",
        PRICES,
        'raise ValueError(f"{self.path}:{i}: bad price row {r}") from exc',
        "continue",
        [T_M + "test_csv_price_provider_missing_file_and_bad_rows"],
    ),
    # -- number post-check ----------------------------------------------------------------
    (
        "invented numbers are caught (everything matches)",
        POST,
        "def matches(n: Num, values: Iterable[Val]) -> bool:\n",
        "def matches(n: Num, values: Iterable[Val]) -> bool:\n    return True\n",
        [
            T_P + "test_invented_percent_is_caught_in_a_realistic_trace",
            T_P + "test_llm_arithmetic_is_caught",
            T_A + "test_number_still_invented_after_repair_is_flagged",
        ],
    ),
    (
        "rounding tolerance is half a unit (10x looser)",
        POST,
        "unit * scale / 2",
        "unit * scale * 5",
        [T_P + "test_rounding_tolerance_follows_written_precision"],
    ),
    (
        "a ratio is a percentage (no x100)",
        POST,
        'yield Val(v * 100, "pct", True)',
        'yield Val(v, "pct", True)',
        [T_P + "test_percent_written_more_precisely_than_display_uses_the_ratio"],
    ),
    (
        "numbers must be cited (every sentence counts as cited)",
        POST,
        "cited_refs = {int(r) for r in MARKER.findall(sentence)} & known",
        "cited_refs = known",
        [
            T_P + "test_uncited_number_is_flagged",
            T_A + "test_uncited_number_is_flagged_after_repair",
        ],
    ),
    (
        "unknown [^ref] markers are flagged (ignored)",
        POST,
        "result.unknown_refs = sorted(markers - known)",
        "result.unknown_refs = []",
        [T_P + "test_unknown_ref_is_flagged"],
    ),
    (
        "labels (years, forms) are not numbers (no label stripping)",
        POST,
        "    for pat in _LABELS:\n",
        "    for pat in []:\n",
        [T_P + "test_labels_are_not_numbers"],
    ),
    (
        "tool values are typed: ids, dates, accessions don't count (raw digits count)",
        POST,
        '    excerpt = item.get("excerpt")\n',
        "    for raw_digits in __import__('re').findall(r'\\d+', json.dumps(item)):\n"
        "        yield Val(Decimal(raw_digits), 'pct', False)\n"
        "        yield Val(Decimal(raw_digits), 'mult', False)\n"
        '    excerpt = item.get("excerpt")\n',
        [
            T_P + "test_invented_percent_is_caught_in_a_realistic_trace",
            T_A + "test_invented_number_caught_after_get_financials",
        ],
    ),
    (
        "units must agree (any kind matches)",
        POST,
        'if v.kind != n.kind and not (n.bare and v.kind == "mult"):',
        "if False:",
        [T_P + "test_units_must_agree"],
    ),
    (
        "a number must be in the cited ref (any ref will do)",
        POST,
        "if cited_refs and matches(n, cited_vals):",
        "if cited_refs and matches(n, every):",
        [T_P + "test_number_from_another_ref_is_miscited"],
    ),
    (
        "sign must agree (ignored)",
        POST,
        "if n.sign and v.signed and v.value != 0 and (v.value > 0) != (n.sign > 0):",
        "if False:",
        [T_P + "test_sign_must_agree"],
    ),
    (
        "question numbers only as a comparison (always fine)",
        POST,
        "if not _comparison_holds(e, verified, _strip_labels(sentence)):",
        "if False:",
        [T_P + "test_question_numbers_only_as_a_comparison"],
    ),
    (
        "small integers skipped only before a count word (always skipped)",
        POST,
        "and bool(_COUNT_WORD.match(stripped, m.end()))",
        "and True",
        [T_P + "test_invented_multiple_and_small_number_are_caught"],
    ),
    (
        "a non-refused answer must cite something (no check)",
        POST,
        "result.no_citations = not refused and not (markers & known)",
        "result.no_citations = False",
        [T_P + "test_answer_must_cite_something_unless_refused"],
    ),
    (
        "a loss written as a plain level fails (unsigned negatives pass)",
        POST,
        "if not n.sign and v.signed and v.value < 0 and not n.neg_context:",
        "if False:",
        [T_P + "test_a_negative_value_written_as_positive_fails"],
    ),
    (
        "dollars and shares do not mix (any amount matches)",
        POST,
        'if (n.money and v.unit == "shares") or (n.shares and v.unit in ("USD", "USD/shares")):',
        "if False:",
        [T_P + "test_dollars_and_shares_do_not_mix"],
    ),
    (
        "an echoed question number needs a true comparison (any comparison word)",
        POST,
        "return any(v < echo.value for v in same)",
        "return True",
        [T_P + "test_question_echo_needs_a_true_comparison"],
    ),
    (
        "list numbering is not a number (checked)",
        POST,
        "    body = blank_list_numbers(text)",
        "    body = text",
        [T_P + "test_numbered_lists_check_only_the_amounts"],
    ),
    (
        "filing numbers keep a stated direction (unsigned)",
        POST,
        "yield Val(-n.value if n.sign < 0 else n.value, n.kind, n.sign != 0, _unit_of(n))",
        "yield Val(n.value, n.kind, False, _unit_of(n))",
        [T_P + "test_excerpt_direction_is_kept"],
    ),
    # -- loop ------------------------------------------------------------------------------
    (
        "exactly one repair turn (repair forever)",
        LOOP,
        "if not res.needs_repair or repair_used:",
        "if not res.needs_repair:",
        [T_A + "test_number_still_invented_after_repair_is_flagged"],
    ),
    (
        "a flagged answer is never 'high' confidence (keep the model's)",
        LOOP,
        'confidence=sub.confidence if res.ok else "low",',
        "confidence=sub.confidence,",
        [T_A + "test_number_still_invented_after_repair_is_flagged"],
    ),
    (
        "at most 10 steps (15)",
        LOOP,
        "while step < max_steps:",
        "while step < max_steps + 5:",
        [T_A + "test_max_steps"],
    ),
    (
        "the repair turn counts toward the 10 steps (one extra)",
        LOOP,
        "while step < max_steps:",
        "while step < max_steps + (1 if repair_used else 0):",
        [T_A + "test_repair_turn_counts_toward_the_step_limit"],
    ),
    (
        "unexpected tool exceptions go back as errors (crash the run)",
        LOOP,
        "                except Exception as exc:  # a bug or bad data must not crash the run\n",
        "                except ZeroDivisionError as exc:\n",
        [T_A + "test_unexpected_tool_exception_goes_back_as_an_error"],
    ),
    (
        "refs reset per run (keep old ones)",
        LOOP,
        "    toolbox.refs.clear()",
        "    pass",
        [T_A + "test_refs_are_reset_per_run"],
    ),
    (
        "parallel tool results go back in one message (one message each)",
        LOOP,
        'messages.append({"role": "user", "content": results})',
        'messages.extend({"role": "user", "content": [r]} for r in results)',
        [T_A + "test_agent_runs_tools_and_citations_flow_into_the_answer"],
    ),
    (
        "tool errors are reported as errors (as success)",
        LOOP,
        'out, err = f"error: {exc}", True',
        'out, err = f"error: {exc}", False',
        [T_A + "test_tool_errors_go_back_to_the_model"],
    ),
    (
        "citations renumbered in order of appearance (keep tool refs)",
        LOOP,
        "order[r] = len(order) + 1",
        "order[r] = r",
        [T_A + "test_agent_runs_tools_and_citations_flow_into_the_answer"],
    ),
    (
        "model refusal stops the run (ignored)",
        LOOP,
        'if resp.stop_reason == "refusal":',
        "if False:",
        [T_A + "test_model_refusal_stop_reason"],
    ),
    # -- tools -----------------------------------------------------------------------------
    (
        "companies outside the universe aren't matched (any fuzzy match)",
        TOOLS,
        "MATCH_CUTOFF = 0.75",
        "MATCH_CUTOFF = 0.0",
        [T_A + "test_resolve_company_outside_universe_says_refuse"],
    ),
    (
        "tools refuse tickers outside the universe (no check)",
        TOOLS,
        '        if t not in {r.ticker for r in self._universe()}:\n            raise ToolError(f"{t} is not in the covered universe; the answer must say so")\n',
        "",
        [T_A + "test_get_financials_refuses_unknown_items_and_companies"],
    ),
    (
        "derived Q4 cites all four facts (FY only)",
        TOOLS,
        "tuple(_fact_operand(ticker, i) for i in p.inputs),",
        "tuple(_fact_operand(ticker, i) for i in p.inputs[:1]),",
        [T_A + "test_get_financials_fiscal_years_and_quarters_with_derived_q4"],
    ),
    (
        "compute reports a missing price (silently)",
        TOOLS,
        'notes = [] if price else [f"no price for {t} in the price file"]',
        "notes = []",
        [T_A + "test_compute_refuses_negative_pe_and_missing_price"],
    ),
    (
        "EBITDA legs share one LTM window (any two LTMs)",
        TOOLS,
        'return last12.as_operand(f"{d.co.ticker} {item} LTM to {end}"), f"LTM to {end}"',
        'return last12.as_operand(f"{d.co.ticker} {item} LTM to {end}"), "LTM"',
        [T_A + "test_ebitda_never_mixes_ltm_windows"],
    ),
    (
        "LTM is not older than the latest fiscal year (any LTM)",
        TOOLS,
        "(fy_end is None or end >= fy_end)",
        "True",
        [T_A + "test_stale_ltm_loses_to_a_newer_fiscal_year"],
    ),
    (
        "balance-sheet inputs from different dates are noted (silent)",
        TOOLS,
        "    if len({o.period_end for o in used}) > 1:\n",
        "    if False:\n",
        [T_A + "test_balance_sheet_dates_that_differ_are_noted"],
    ),
    (
        "balance-date notes only for inputs the metric uses (all three)",
        TOOLS,
        "used = [o for o in relevant.get(m, (debt, cash, shares)) if o is not None]",
        "used = [o for o in (debt, cash, shares) if o is not None]",
        [T_A + "test_market_cap_has_no_note_about_debt_or_cash_dates"],
    ),
    (
        "stale balance-sheet inputs are refused (any age)",
        TOOLS,
        "        if age > MAX_BALANCE_AGE_DAYS:\n            self.stale[item] = (",
        "        if False:\n            self.stale[item] = (",
        [T_A + "test_stale_share_count_is_refused_not_used"],
    ),
    (
        "an old but usable balance carries an age note (silent)",
        TOOLS,
        "        if age > NOTE_BALANCE_AGE_DAYS:\n            self.stale[item] = (",
        "        if False:\n            self.stale[item] = (",
        [T_A + "test_old_but_usable_share_count_is_used_with_an_age_note"],
    ),
    # -- cost ------------------------------------------------------------------------------
    (
        "cost is per million tokens (per thousand)",
        LLM,
        "MILLION = Decimal(1_000_000)",
        "MILLION = Decimal(1_000)",
        [T_A + "test_cost_accounting"],
    ),
    # -- sentence rules in the repair turn (ADR 0011) ---------------------------------------
    (
        "uncovered claims get the repair turn (only numbers do)",
        POST,
        "        return not self.ok or bool(self.uncovered_claims or self.search_talk)",
        "        return not self.ok",
        [T_A + "test_uncovered_claim_and_search_talk_get_the_repair_turn"],
    ),
    (
        "the loop runs the sentence rules (never)",
        LOOP,
        "            claims = coverage.claim_problems(sub.text)",
        "            claims = coverage.ClaimProblems()",
        [T_A + "test_uncovered_claim_and_search_talk_get_the_repair_turn"],
    ),
    (
        "a worse wording repair keeps the first answer (takes the repair)",
        LOOP,
        "    return res0.ok and (not res1.ok or sub1.refused != sub0.refused)",
        "    return False",
        [T_A + "test_a_wording_repair_that_breaks_a_number_or_refuses_keeps_the_first_answer"],
    ),
    (
        "a flipped refusal counts as worse (only number problems)",
        LOOP,
        "    return res0.ok and (not res1.ok or sub1.refused != sub0.refused)",
        "    return res0.ok and not res1.ok",
        [T_A + "test_a_wording_repair_that_breaks_a_number_or_refuses_keeps_the_first_answer"],
    ),
    (
        "only a wording repair is held to `refused` (any repair)",
        LOOP,
        "    return res0.ok and (not res1.ok or sub1.refused != sub0.refused)",
        "    return res0.ok and not res1.ok or sub1.refused != sub0.refused",
        [T_A + "test_a_number_repair_that_ends_in_a_refusal_is_accepted"],
    ),
    (
        "a plain-text repair is held to the kept-first rule (it replaces a good answer)",
        LOOP,
        "                if first is not None and _worse(first, (sub, res)):  # plain text is a repair too",
        "                if False:",
        [T_A + "test_a_plain_text_reply_to_a_wording_repair_cannot_replace_a_good_answer"],
    ),
    (
        "the wording-fix line only when the numbers passed (always)",
        POST,
        "        if self.ok and (self.uncovered_claims or self.search_talk):",
        "        if self.uncovered_claims or self.search_talk:",
        [T_A + "test_the_wording_fix_line_only_comes_when_the_numbers_passed"],
    ),
    (
        "cut off / truncated only beside the search's nouns (anywhere)",
        COV,
        r'    r"|^(?=.*\b(?:excerpts?|passages?|chunks?|retrieved|text\s+I)\b)"',
        '    r"|^(?=)"',
        [T_C + "test_plain_statements_about_the_filings_are_not_search_talk"],
    ),
    (
        "refusals are not sent back for sentences (they are)",
        LOOP,
        "        if not sub.refused:",
        "        if True:",
        [T_A + "test_refusals_and_plain_absence_statements_are_not_sent_back"],
    ),
    (
        "search talk is flagged even with a marker (only uncited)",
        COV,
        '        if SEARCH_TALK.search(_ABSENCE.sub("", sent)):',
        '        if not refs and SEARCH_TALK.search(_ABSENCE.sub("", sent)):',
        [T_C + "test_search_talk_is_flagged_even_with_a_marker"],
    ),
    (
        "a plain 'not in the filings' is allowed (flagged)",
        COV,
        "            and not _ABSENCE.search(sent)",
        "            and True",
        [T_C + "test_plain_statements_about_the_filings_are_not_search_talk"],
    ),
    (
        "short connectors are not claims (any length)",
        COV,
        "MIN_CLAIM_WORDS = 4",
        "MIN_CLAIM_WORDS = 1",
        [T_C + "test_uncovered_claims_use_the_judges_coverage_rules"],
    ),
    (
        "plural form names are labels (10-Qs leaves a 10)",
        POST,
        '(?:/A)?s?\\b", re.I),  # "10-Qs" too',
        '(?:/A)?\\b", re.I),  # "10-Qs" too',
        [T_P + "test_labels_are_not_numbers"],
    ),
    # -- citations cover what the model read; read_section (ADR 0012) ---------------------
    (
        "a search citation covers only the shown excerpt (the whole chunk)",
        TOOLS,
        "            cite, body = shown(h, texts[h.chunk_id], EXCERPT_CHARS)",
        "            cite, body = h, texts[h.chunk_id][:EXCERPT_CHARS]",
        [T_A + "test_a_search_citation_covers_only_the_excerpt_the_model_sees"],
    ),
    (
        "read_section stops at the section's end (reads into the next item)",
        TOOLS,
        "            end = min((e for _, e in sections), default=length)",
        "            end = length",
        [T_A + "test_read_section_continues_the_excerpt_to_the_end_of_its_section"],
    ),
    (
        "read_section says when the section continues (never)",
        TOOLS,
        "            more = bool(window[lead + len(part) :].strip()) or prev.char_end + len(window) < end",
        "            more = False",
        [T_A + "test_read_section_reads_at_most_read_chars"],
    ),
    (
        "read_section only continues filing excerpts (any ref)",
        TOOLS,
        "        if not isinstance(prev, Citation):",
        "        if prev is None:",
        [T_A + "test_read_section_refuses_refs_that_are_not_filing_text"],
    ),
    (
        "the no-search ablation drops read_section too (keeps it)",
        TOOLS,
        '            frozenset() if self.search_enabled else frozenset({"search_filings", "read_section"})',
        '            frozenset() if self.search_enabled else frozenset({"search_filings"})',
        [T_A + "test_no_search_ablation_also_drops_read_section"],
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
