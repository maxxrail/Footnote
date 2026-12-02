"""The HTTP API on the synthetic corpus, with a scripted LLM (no network, no model)."""

from __future__ import annotations

import datetime as dt
import json
import logging
import time
from collections.abc import Callable, Iterator
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select

from analyst.agent.loop import run as run_agent
from analyst.agent.tools import ToolBox
from analyst.api.app import create_app
from analyst.api.obs import JsonFormatter, request_id_var
from analyst.api.security import RateLimiter, key_id, match_key
from analyst.api.services import (
    LLMUnavailable,
    ReplayBook,
    Services,
    build_services,
    check_replay_corpus,
)
from analyst.config import Settings
from analyst.db.models import AskRun, RequestTrace, WorkflowRun
from analyst.evals.datasets import DATASETS
from analyst.llm.client import LLMClient, capped_cost_usd
from analyst.llm.fake import ScriptedLLM, tool_call
from analyst.metrics.prices import CsvPriceProvider
from analyst.retrieval import index as index_mod
from analyst.retrieval.embed import HashEmbedder
from tests.fin_corpus import UNIVERSE_CSV, SessionFactory, seed, seed_peer

KEY = "test-key-0123456789"  # gitleaks:allow (a fake key for tests)
HEAD = {"X-API-Key": KEY}
REPO = Path(__file__).resolve().parents[1]


def answering_llm() -> ScriptedLLM:
    """Searches CHIP's MD&A, gets its revenue, then cites both."""

    def submit(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        refs: dict[str, int] = {}
        for m in messages:
            if m["role"] == "user" and isinstance(m["content"], list):
                for b in m["content"]:
                    data = json.loads(b["content"])
                    item = data["results"][0]
                    if "values" in item:
                        refs["fact"] = item["values"][-1]["ref"]
                    else:
                        refs["filing"] = item["ref"]
        return [
            tool_call(
                "submit_answer",
                text=(
                    f"Management credited data center demand [^{refs['filing']}]. "
                    f"FY2025 revenue was $1.50B [^{refs['fact']}]."
                ),
                confidence="high",
                refused=False,
            )
        ]

    llm = ScriptedLLM(
        [
            [
                tool_call("get_financials", ticker="CHIP", metrics=["revenue"], periods=1),
                tool_call(
                    "search_filings", query="operating margin", ticker="CHIP", section="Item 7"
                ),
            ],
            submit,
        ]
    )
    llm.model = "claude-sonnet-5-5"  # priced, so the run has a cost
    return llm


class Env:
    def __init__(self, client: TestClient, services: Services, sf: SessionFactory) -> None:
        self.client, self.services, self.sf = client, services, sf


def make_env(
    session_factory: SessionFactory,
    tmp_path: Path,
    llm_for: Callable[[str], LLMClient] | None = None,
    workflow_llm: Callable[[], LLMClient] | None = None,
    **overrides: Any,
) -> Env:
    (tmp_path / "universe.csv").write_text(UNIVERSE_CSV, encoding="utf-8")
    (tmp_path / "prices.csv").write_text(
        "ticker,date,close\nCHIP,2026-11-20,50\nFAB,2026-11-20,30\nBANK,2026-11-20,20\n",
        encoding="utf-8",
    )
    (tmp_path / "summary.json").write_text('{"accuracy": 0.879}', encoding="utf-8")
    values: dict[str, Any] = {
        "api_keys": SecretStr(f"{KEY},other-key-xyz"),
        "output_dir": tmp_path / "out",
        "web_dist": tmp_path / "no-web",
        "eval_summary": tmp_path / "summary.json",
        **overrides,
    }
    settings = Settings(_env_file=None, **values)

    def no_workflow_llm() -> LLMClient:
        raise LLMUnavailable("no model in this test")

    services = Services(
        settings=settings,
        session_factory=session_factory,
        prices=CsvPriceProvider(tmp_path / "prices.csv"),
        universe_path=tmp_path / "universe.csv",
        llm_for=llm_for or (lambda q: answering_llm()),
        examples=["What was CHIP's revenue?"],
        embedder=HashEmbedder,
        workflow_llm=workflow_llm or no_workflow_llm,
    )
    return Env(TestClient(create_app(services)), services, session_factory)


@pytest.fixture
def corpus(session_factory: SessionFactory, tmp_path: Path) -> SessionFactory:
    raw = tmp_path / "raw"
    seed(session_factory, raw)
    seed_peer(session_factory)
    index_mod.run(raw, session_factory, embedder=HashEmbedder())
    return session_factory


@pytest.fixture
def env(corpus: SessionFactory, tmp_path: Path) -> Iterator[Env]:
    e = make_env(corpus, tmp_path)
    with e.client:
        yield e


def events(body: str) -> list[tuple[str, Any]]:
    out = []
    for block in body.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines() if not line.startswith(":"))
        if lines:
            out.append((lines["event"], json.loads(lines["data"])))
    return out


def ask(env: Env, question: str = "Why did CHIP's margin expand?") -> list[tuple[str, Any]]:
    r = env.client.post("/ask", json={"question": question}, headers=HEAD)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/event-stream")
    return events(r.text)


# -- auth, request ids, logs -------------------------------------------------------------


def test_health_and_config_are_public(env: Env) -> None:
    h = env.client.get("/health")
    assert h.status_code == 200 and h.json()["db"] == "ok"
    c = env.client.get("/config").json()
    assert c["auth_required"] is True and c["examples"] == ["What was CHIP's revenue?"]


def test_api_key_is_required_and_checked(env: Env) -> None:
    assert env.client.get("/companies").status_code == 401
    prefix = env.client.get("/companies", headers={"X-API-Key": KEY[:8]})
    assert prefix.status_code == 401
    bad = env.client.get("/companies", headers={"X-API-Key": "nope"})
    assert bad.status_code == 401 and bad.json()["request_id"]
    ok = env.client.get("/companies", headers=HEAD)
    assert ok.status_code == 200
    assert {c["ticker"] for c in ok.json()} == {"CHIP", "BANK", "FAB"}
    chip = next(c for c in ok.json() if c["ticker"] == "CHIP")
    assert chip["indexed_filings"] >= 1


def test_no_keys_configured_means_open(corpus: SessionFactory, tmp_path: Path) -> None:
    e = make_env(corpus, tmp_path, api_keys=SecretStr(""))
    assert e.client.get("/companies").status_code == 200
    assert e.client.get("/config").json()["auth_required"] is False


def test_request_id_is_echoed_or_made(env: Env) -> None:
    mine = env.client.get("/companies", headers={**HEAD, "X-Request-ID": "abc12345-req"})
    assert mine.headers["x-request-id"] == "abc12345-req"
    unsafe = env.client.get("/companies", headers={**HEAD, "X-Request-ID": "bad id\n"})
    assert (
        unsafe.headers["x-request-id"] != "bad id\n" and len(unsafe.headers["x-request-id"]) == 32
    )


def test_logs_are_json_with_request_id_and_never_the_key(
    env: Env, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="analyst.api"):
        env.client.get("/companies", headers={**HEAD, "X-Request-ID": "trace-me-123"})
    rec = next(r for r in caplog.records if r.getMessage() == "request")
    token = request_id_var.set("trace-me-123")
    try:
        line = json.loads(JsonFormatter().format(rec))
    finally:
        request_id_var.reset(token)
    assert line["msg"] == "request" and line["status"] == 200 and line["path"] == "/companies"
    assert line["key_id"] == key_id(KEY) and line["request_id"] == "trace-me-123"
    assert KEY not in caplog.text


def test_match_key_and_rate_limiter() -> None:
    assert match_key("b", ["a", "b"]) == key_id("b")
    assert match_key("c", ["a", "b"]) is None and match_key(None, ["a"]) is None
    assert match_key("secret", ["secret-key"]) is None  # a prefix of a key is not the key
    now = [0.0]
    rl = RateLimiter(2, 60, clock=lambda: now[0])
    assert rl.hit("k") is None and rl.hit("k") is None
    assert rl.hit("k") == pytest.approx(60)
    assert rl.hit("other") is None  # per caller
    now[0] = 60.5
    assert rl.hit("k") is None  # the window slid


def test_rate_limit_returns_429_with_retry_after(corpus: SessionFactory, tmp_path: Path) -> None:
    e = make_env(corpus, tmp_path, rate_limit_per_minute=2)
    codes = [e.client.get("/companies", headers=HEAD).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    r = e.client.get("/companies", headers=HEAD)
    assert int(r.headers["retry-after"]) >= 1
    # another key has its own budget
    assert e.client.get("/companies", headers={"X-API-Key": "other-key-xyz"}).status_code == 200


# -- /ask ---------------------------------------------------------------------------------


def test_ask_streams_steps_then_a_cited_answer_and_stores_the_run(env: Env) -> None:
    evs = ask(env)
    kinds = [k for k, _ in evs]
    assert kinds[0] == "start" and kinds[-1] == "answer"
    assert kinds.count("llm") == 2
    assert [d["tool"] for k, d in evs if k == "step"] == [
        "get_financials",
        "search_filings",
        "submit_answer",
    ]
    answer = evs[-1][1]
    assert answer["text"].startswith("Management credited data center demand [^1].")
    assert [c.get("kind", "filing") for c in answer["citations"]] == ["filing", "fact"]
    assert answer["uncited_numbers"] == [] and answer["unverified_numbers"] == []
    with env.sf() as s:
        run = s.get(AskRun, answer["run_id"])
        assert run is not None and run.status == "answered" and run.api_key_id == key_id(KEY)
        assert run.cost_usd is not None and run.cost_usd > 0
        assert run.request_id == evs[0][1]["request_id"]

    listed = env.client.get("/runs", headers=HEAD).json()
    assert listed[0]["id"] == answer["run_id"] and listed[0]["citations"] == 2
    detail = env.client.get(f"/runs/{answer['run_id']}", headers=HEAD).json()
    assert detail["answer"]["text"] == answer["text"]
    assert env.client.get("/runs/999999", headers=HEAD).status_code == 404


def test_ask_is_traced_with_llm_and_tool_spans(env: Env) -> None:
    evs = ask(env)
    rid = evs[0][1]["request_id"]
    with env.sf() as s:
        tr = s.scalars(select(RequestTrace).where(RequestTrace.request_id == rid)).one()
    assert tr.route == "/ask" and tr.status_code == 200
    names = [sp["name"] for sp in tr.spans]
    assert names[0] == "POST /ask"
    assert names.count("llm") == 2
    assert {"tool get_financials", "tool search_filings"} <= set(names)
    root = tr.spans[0]
    assert all(sp["start_ms"] >= 0 for sp in tr.spans)
    assert all(sp["start_ms"] <= root["duration_ms"] for sp in tr.spans[1:])
    traces = env.client.get("/admin/traces", headers=HEAD).json()
    assert any(t["request_id"] == rid for t in traces)


def test_ask_when_the_model_is_unavailable_is_503(corpus: SessionFactory, tmp_path: Path) -> None:
    def unavailable(q: str) -> LLMClient:
        raise LLMUnavailable("ANTHROPIC_API_KEY is not set on the server.")

    e = make_env(corpus, tmp_path, llm_for=unavailable)
    r = e.client.post("/ask", json={"question": "anything at all"}, headers=HEAD)
    assert r.status_code == 503 and "ANTHROPIC_API_KEY" in r.json()["detail"]


def test_agent_failure_streams_an_error_and_is_stored(
    corpus: SessionFactory, tmp_path: Path
) -> None:
    e = make_env(corpus, tmp_path, llm_for=lambda q: ScriptedLLM([]))  # no turns: it raises
    evs = events(e.client.post("/ask", json={"question": "boom?"}, headers=HEAD).text)
    assert evs[-1][0] == "error" and "ran out of turns" in evs[-1][1]["detail"]
    with e.sf() as s:
        run = s.get(AskRun, evs[-1][1]["run_id"])
        assert run is not None and run.status == "error" and run.answer is None


def test_question_validation(env: Env) -> None:
    assert env.client.post("/ask", json={"question": "x"}, headers=HEAD).status_code == 422
    assert env.client.post("/ask", json={}, headers=HEAD).status_code == 422


def test_daily_spend_cap_blocks_model_calls(corpus: SessionFactory, tmp_path: Path) -> None:
    e = make_env(corpus, tmp_path, daily_spend_cap_usd=1.0)
    q = {"question": "Why did CHIP's margin expand?"}
    with e.sf() as s:  # yesterday's spend doesn't count toward today's cap
        s.add(
            AskRun(
                request_id="y",
                question="q",
                status="answered",
                cost_usd=Decimal("9"),
                ms=1,
                created_at=dt.datetime.now(dt.UTC) - dt.timedelta(days=1, hours=1),
            )
        )
    assert events(e.client.post("/ask", json=q, headers=HEAD).text)[-1][0] == "answer"
    with e.sf() as s:  # today: asks + workflows reach $1
        s.add(
            AskRun(request_id="x", question="q", status="answered", cost_usd=Decimal("0.6"), ms=1)
        )
        s.add(WorkflowRun(type="tearsheet", inputs={}, status="succeeded", cost_usd=Decimal("0.5")))
    r = e.client.post("/ask", json=q, headers=HEAD)
    assert r.status_code == 429 and "spend cap ($1.00)" in r.json()["detail"]
    # deterministic workflows still run
    ok = e.client.post("/workflows/comps", json={"ticker": "CHIP"}, headers=HEAD)
    assert ok.status_code == 202


def test_replay_mode_ignores_the_spend_cap(corpus: SessionFactory, tmp_path: Path) -> None:
    e = make_env(corpus, tmp_path, daily_spend_cap_usd=0.0, llm_mode="replay")
    evs = events(
        e.client.post("/ask", json={"question": "Why did CHIP's margin expand?"}, headers=HEAD).text
    )
    assert evs[-1][0] == "answer"


def test_model_calls_have_an_hourly_limit_per_key(corpus: SessionFactory, tmp_path: Path) -> None:
    e = make_env(corpus, tmp_path, model_calls_per_hour=1)
    ask(e)
    r = e.client.post("/ask", json={"question": "again please"}, headers=HEAD)
    assert r.status_code == 429 and "per hour" in r.json()["detail"]


# -- citations -----------------------------------------------------------------------------


def test_resolve_a_filing_citation_gives_exact_text_context_and_sec_url(env: Env) -> None:
    cite = next(c for c in ask(env)[-1][1]["citations"] if "char_start" in c)
    r = env.client.get(
        "/citations/resolve",
        params={
            "accession": cite["accession"],
            "char_start": cite["char_start"],
            "char_end": cite["char_end"],
            "text_sha256": cite["text_sha256"],
        },
        headers=HEAD,
    ).json()
    assert r["verified"] is True
    assert r["text"].startswith(cite["snippet"].removesuffix("…"))
    assert len(r["text"]) == cite["char_end"] - cite["char_start"]
    assert r["before"] and r["after"]  # surrounding text to show around the highlight
    assert r["section"] == cite["section"] and r["ticker"] == "CHIP"
    assert r["sec_url"] == cite["url"]
    assert r["filing_index_url"].startswith("https://www.sec.gov/Archives/edgar/data/1/")

    tampered = env.client.get(
        "/citations/resolve",
        params={
            **{k: cite[k] for k in ("accession", "char_start")},
            "char_end": cite["char_end"],
            "text_sha256": "0" * 64,
        },
        headers=HEAD,
    ).json()
    assert tampered["verified"] is False


def test_resolve_a_fact_citation_and_bad_requests(env: Env) -> None:
    fact = next(c for c in ask(env)[-1][1]["citations"] if c.get("kind") == "fact")
    r = env.client.get("/citations/resolve", params={"fact_id": fact["fact_id"]}, headers=HEAD)
    body = r.json()
    assert body["value"] == fact["value"] and body["concept"] == fact["concept"]
    assert body["sec_url"] == fact["url"]
    get = env.client.get
    assert get("/citations/resolve", params={"fact_id": 10**9}, headers=HEAD).status_code == 404
    assert get("/citations/resolve", headers=HEAD).status_code == 422
    missing: dict[str, str | int] = {
        "accession": "0000000000-00-000000",
        "char_start": 0,
        "char_end": 5,
    }
    assert get("/citations/resolve", params=missing, headers=HEAD).status_code == 404
    backwards = {"accession": fact["accession"], "char_start": 9, "char_end": 3}
    assert get("/citations/resolve", params=backwards, headers=HEAD).status_code == 422


# -- workflows ------------------------------------------------------------------------------


def wait_for(env: Env, run_id: int, timeout: float = 30) -> dict[str, Any]:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        body = env.client.get(f"/workflows/{run_id}", headers=HEAD).json()
        if body["status"] in ("succeeded", "failed"):
            return body
        time.sleep(0.05)
    raise AssertionError(f"workflow {run_id} did not finish")


def test_comps_workflow_runs_in_the_background_and_serves_its_file(env: Env) -> None:
    r = env.client.post("/workflows/comps", json={"ticker": "chip"}, headers=HEAD)
    assert r.status_code == 202
    run_id = r.json()["id"]
    body = wait_for(env, run_id)
    assert body["status"] == "succeeded", body
    assert body["inputs"]["ticker"] == "CHIP" and body["cost_usd"] == 0
    (f,) = body["files"]
    assert f["name"].startswith("comps_CHIP_") and f["name"].endswith(".xlsx")
    dl = env.client.get(f["url"], headers=HEAD)
    assert dl.status_code == 200 and dl.content[:2] == b"PK"  # an xlsx is a zip
    assert env.client.get(f["url"]).status_code == 401
    # only files the run recorded can be downloaded
    for name in ("other.xlsx", "pyproject.toml", f["name"].upper()):
        r = env.client.get(f"/workflows/{run_id}/files/{name}", headers=HEAD)
        assert r.status_code == 404, name
    assert any(w["id"] == run_id for w in env.client.get("/workflows", headers=HEAD).json())


def test_workflow_errors(env: Env) -> None:
    post = env.client.post
    assert post("/workflows/nope", json={"ticker": "CHIP"}, headers=HEAD).status_code == 404
    # the tearsheet calls the model, which this server doesn't have
    assert post("/workflows/tearsheet", json={"ticker": "CHIP"}, headers=HEAD).status_code == 503
    bad = wait_for(
        env, post("/workflows/comps", json={"ticker": "TSLA"}, headers=HEAD).json()["id"]
    )
    assert bad["status"] == "failed" and "TSLA is not in the covered universe" in bad["summary"]
    assert env.client.get("/workflows/999999", headers=HEAD).status_code == 404


def test_startup_fails_runs_a_restart_interrupted(corpus: SessionFactory, tmp_path: Path) -> None:
    with corpus() as s:
        row = WorkflowRun(type="comps", inputs={"ticker": "CHIP"}, status="running")
        s.add(row)
        s.flush()
        stale = row.id
    e = make_env(corpus, tmp_path)
    with e.client:  # runs the lifespan
        body = e.client.get(f"/workflows/{stale}", headers=HEAD).json()
    assert body["status"] == "failed" and "restarted" in body["summary"]


# -- admin -----------------------------------------------------------------------------------


def test_admin_stats(env: Env) -> None:
    ask(env)
    ask(env)
    stats = env.client.get("/admin/stats", headers=HEAD).json()
    assert stats["queries"] == 2 and stats["by_status"] == {"answered": 2}
    assert stats["p95_ms"] is not None and stats["p95_ms"] >= stats["p50_ms"]
    assert stats["spend_usd"] > 0 and stats["spend_today_usd"] == pytest.approx(stats["spend_usd"])
    (today,) = stats["days"]
    assert today["queries"] == 2
    assert stats["eval_baseline"] == {"accuracy": 0.879}


# -- replay mode --------------------------------------------------------------------------


def test_replay_book_answers_only_recorded_questions() -> None:
    book = ReplayBook(REPO / "evals/recordings/smoke.json", DATASETS / "smoke.jsonl")
    assert len(book.questions) == 20
    q = book.questions[0]
    llm = book.llm_for("  " + q.upper() + " ")  # whitespace and case don't matter
    assert llm.model == "claude-sonnet-5-5"
    with pytest.raises(LLMUnavailable, match="example questions"):
        book.llm_for("What is the meaning of life?")


# -- review fixes: spend accounting, cancellation, traces, replay guard --------------------


def test_an_unpriced_model_still_counts_toward_the_spend_cap(
    corpus: SessionFactory, tmp_path: Path
) -> None:
    def unpriced(q: str) -> LLMClient:
        llm = answering_llm()
        llm.model = "some-future-model"  # not in PRICES: the trace's cost is None
        return llm

    e = make_env(corpus, tmp_path, llm_for=unpriced)
    answer = ask(e)[-1][1]
    assert answer["trace"]["usage"]["cost_usd"] is None
    with e.sf() as s:
        run = s.get(AskRun, answer["run_id"])
        assert run is not None
        # 2 calls x (100 in, 20 out) at the highest known prices ($5 in, $25 out per M)
        assert run.cost_usd == capped_cost_usd("x", 200, 40) == Decimal("0.002")


def test_a_failed_run_still_records_what_it_spent(corpus: SessionFactory, tmp_path: Path) -> None:
    def one_turn(q: str) -> LLMClient:
        llm = ScriptedLLM(
            [[tool_call("get_financials", ticker="CHIP", metrics=["revenue"], periods=1)]]
        )
        llm.model = "claude-sonnet-5-5"
        return llm  # the second model call raises: the run fails after one paid call

    e = make_env(corpus, tmp_path, llm_for=one_turn)
    evs = events(e.client.post("/ask", json={"question": "boom?"}, headers=HEAD).text)
    assert evs[-1][0] == "error"
    with e.sf() as s:
        run = s.get(AskRun, evs[-1][1]["run_id"])
        assert run is not None and run.status == "error"
        assert run.cost_usd == capped_cost_usd("claude-sonnet-5-5", 100, 20) > 0


def test_on_event_can_stop_a_run(corpus: SessionFactory, tmp_path: Path) -> None:
    class Stop(Exception):
        pass

    llm = answering_llm()
    box = ToolBox(
        session_factory=corpus,
        prices=CsvPriceProvider(tmp_path / "none.csv"),
        universe_path=tmp_path / "u.csv",
        embedder=HashEmbedder(),
    )
    (tmp_path / "u.csv").write_text(UNIVERSE_CSV, encoding="utf-8")

    def stop(e: object) -> None:
        raise Stop

    with pytest.raises(Stop):
        run_agent("Why?", llm, box, on_event=stop)
    assert len(llm.requests) == 1  # stopped after the first model call: no more spend


def test_workflow_runs_get_their_own_trace(env: Env) -> None:
    r = env.client.post(
        "/workflows/comps", json={"ticker": "CHIP"}, headers={**HEAD, "X-Request-ID": "wf-trace-1"}
    )
    run_id = r.json()["id"]
    wait_for(env, run_id)
    deadline = time.monotonic() + 10
    rows: list[RequestTrace] = []
    while time.monotonic() < deadline and not rows:
        with env.sf() as s:
            rows = list(
                s.scalars(
                    select(RequestTrace).where(
                        RequestTrace.request_id == "wf-trace-1", RequestTrace.method == "RUN"
                    )
                )
            )
        time.sleep(0.05)
    (tr,) = rows
    assert tr.route == "workflow comps" and tr.status_code == 200
    assert tr.spans[0]["name"] == "workflow comps"
    steps = tr.spans[1:]
    assert len(steps) >= 2 and all(sp["name"].startswith("step ") for sp in steps)


def test_401s_and_status_polls_are_not_stored_as_traces(env: Env) -> None:
    env.client.get("/companies", headers={"X-Request-ID": "unauth-12345"})
    run_id = env.client.post("/workflows/comps", json={"ticker": "CHIP"}, headers=HEAD).json()["id"]
    env.client.get(f"/workflows/{run_id}", headers={**HEAD, "X-Request-ID": "poll-1234567"})
    wait_for(env, run_id)
    with env.sf() as s:
        ids = set(s.scalars(select(RequestTrace.request_id)))
    assert "unauth-12345" not in ids and "poll-1234567" not in ids


def test_validation_errors_carry_the_request_id(env: Env) -> None:
    r = env.client.post("/ask", json={}, headers={**HEAD, "X-Request-ID": "bad-body-123"})
    assert r.status_code == 422 and r.json()["request_id"] == "bad-body-123"
    nf = env.client.get("/no-such-route", headers={"X-Request-ID": "no-route-123"})
    assert nf.status_code == 404 and nf.json()["request_id"] == "no-route-123"


def test_startup_deletes_old_traces(corpus: SessionFactory, tmp_path: Path) -> None:
    old = dt.datetime.now(dt.UTC) - dt.timedelta(days=31)
    with corpus() as s:
        s.add(RequestTrace(request_id="old-trace", method="GET", route="/x", status_code=200,
                           ms=1, spans=[], created_at=old))  # fmt: skip
        s.add(RequestTrace(request_id="new-trace", method="GET", route="/x", status_code=200,
                           ms=1, spans=[]))  # fmt: skip
    e = make_env(corpus, tmp_path)
    with e.client, corpus() as s:
        ids = set(s.scalars(select(RequestTrace.request_id)))
    assert "old-trace" not in ids and "new-trace" in ids


def test_replay_mode_over_http_refuses_unrecorded_questions(
    corpus: SessionFactory, tmp_path: Path
) -> None:
    book = ReplayBook(REPO / "evals/recordings/smoke.json", DATASETS / "smoke.jsonl")
    e = make_env(corpus, tmp_path, llm_for=book.llm_for, llm_mode="replay")
    r = e.client.post("/ask", json={"question": "What is CHIP's revenue?"}, headers=HEAD)
    assert r.status_code == 503 and "example questions" in r.json()["detail"]


def test_replay_mode_refuses_a_corpus_it_was_not_recorded_on(corpus: SessionFactory) -> None:
    with pytest.raises(SystemExit, match="LLM_MODE=replay needs the corpus"):
        check_replay_corpus(corpus)  # CHIP/BANK/FAB, not the seed tickers


def test_anthropic_mode_refuses_an_unpriced_model() -> None:
    settings = Settings(_env_file=None, llm_mode="anthropic", anthropic_model="mystery-model")
    with pytest.raises(SystemExit, match="has no price"):
        build_services(settings)
