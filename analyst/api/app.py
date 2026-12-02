"""The FastAPI app.

    uv run python -m analyst.api            # http://localhost:8000 (UI at /, docs at /docs)

Routes (all JSON; every one except /health and /config needs `X-API-Key` when API_KEYS
is set):
- `POST /ask` streams Server-Sent Events: `start`, then `llm` and `step` as the agent
  works, then `answer` (the full `Answer`, citations included) or `error`.
- `POST /workflows/{type}` starts comps / tearsheet / earnings in the background;
  `GET /workflows/{id}` gives status, cost and download links.
- `GET /citations/resolve` returns the exact cited text, its surroundings and the SEC URL.
- `GET /companies`, `GET /runs`, `GET /admin/stats`, `GET /admin/traces`, `GET /health`.

Guards: per-key rate limits, a per-key hourly cap on model calls, and a daily $ cap on
model spend (`DAILY_SPEND_CAP_USD`). Every request gets an id, a JSON log line and a
stored trace (`request_traces`).
"""

from __future__ import annotations

import asyncio
import contextvars
import datetime as dt
import json
import logging
import threading
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.routing import APIRoute
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import delete, func, select, text
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

import analyst
from analyst.agent.loop import Answer, LLMCall, Step
from analyst.agent.loop import run as run_agent
from analyst.agent.tools import ToolBox
from analyst.api import obs
from analyst.api.security import RateLimiter, key_id, match_key
from analyst.api.services import LLMUnavailable, Services
from analyst.db.models import (
    AskRun,
    Company,
    Fact,
    Filing,
    FilingSection,
    FilingText,
    RequestTrace,
    WorkflowRun,
)
from analyst.llm.client import LLMClient, capped_cost_usd
from analyst.retrieval.citation import text_hash
from analyst.workflows.base import Context, Workflow
from analyst.workflows.base import Result as WorkflowResult
from analyst.workflows.comps import Comps
from analyst.workflows.earnings import Earnings
from analyst.workflows.tearsheet import Tearsheet

log = logging.getLogger("analyst.api")

WORKFLOWS: dict[str, type[Workflow]] = {w.name: w for w in (Comps, Tearsheet, Earnings)}
NEEDS_MODEL = {"tearsheet", "earnings"}
CONTEXT_CHARS = 600  # text shown around a cited span
UNTRACED = {"/health", "/config"}  # API routes not stored as traces (polled often)
POLLED = {"/workflows/{run_id}"}  # GETs the UI polls; their traces would crowd out the rest


# -- request ids, logs and traces -----------------------------------------------------------


class TraceMiddleware:
    """Pure ASGI (so it sees the end of a streamed body): sets the request id and tracer,
    logs one line per request and stores its trace once the response has been sent."""

    def __init__(self, app: ASGIApp, store: Callable[[RequestTrace], None]) -> None:
        self.app = app
        self.store = store

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        rid = obs.new_request_id(headers.get("x-request-id"))
        tracer = obs.Tracer()
        rid_token = obs.request_id_var.set(rid)
        tr_token = obs.tracer_var.set(tracer)
        status = 500

        async def send_wrapped(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message.setdefault("headers", [])
                message["headers"] = [*message["headers"], (b"x-request-id", rid.encode())]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapped)
        finally:
            ms = int(tracer.now_ms())
            path: str = scope["path"]
            matched = scope.get("route")
            route = matched.path if isinstance(matched, APIRoute) else path
            state = scope.get("state") or {}
            log.info(
                "request",
                extra={
                    "method": scope["method"],
                    "path": path,
                    "status": status,
                    "ms": ms,
                    "key_id": state.get("key_id"),
                },
            )
            polled = scope["method"] == "GET" and route in POLLED
            if (
                isinstance(matched, APIRoute)
                and route not in UNTRACED
                and status != 401
                and not polled
            ):
                root = obs.Span(f"{scope['method']} {route}", 0, ms, {"status": status})
                row = RequestTrace(
                    request_id=rid,
                    method=scope["method"],
                    route=route[:128],
                    status_code=status,
                    ms=ms,
                    api_key_id=state.get("key_id"),
                    spans=[root.as_dict(), *(s.as_dict() for s in tracer.spans)],
                )
                try:
                    await asyncio.to_thread(self.store, row)
                except Exception:  # a trace must never fail the request
                    log.exception("could not store the request trace")
            obs.tracer_var.reset(tr_token)
            obs.request_id_var.reset(rid_token)


class ClientGone(Exception):
    """Raised inside the agent run when its SSE client has disconnected."""


# -- request and response bodies -------------------------------------------------------------


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class WorkflowIn(BaseModel):
    ticker: str = Field(min_length=1, max_length=16)
    peers: list[str] | None = None


def _money(v: Decimal | None) -> float | None:
    return None if v is None else float(v)


def _today_utc() -> dt.datetime:
    now = dt.datetime.now(dt.UTC)
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


def _status(answer: Answer) -> Literal["answered", "refused"]:
    return "refused" if answer.refused else "answered"


# -- the app -----------------------------------------------------------------------------------


def create_app(services: Services) -> FastAPI:
    settings = services.settings
    keys = settings.api_key_list
    general = RateLimiter(settings.rate_limit_per_minute, 60)
    model_calls = RateLimiter(settings.model_calls_per_hour, 3600)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        await asyncio.to_thread(_fail_interrupted_runs)
        yield
        services.executor.shutdown(wait=False, cancel_futures=True)

    def _fail_interrupted_runs() -> None:
        """Runs left queued or running by a restart will never finish; old traces go."""
        try:
            with services.session_factory() as s:
                cutoff = dt.datetime.now(dt.UTC) - dt.timedelta(days=settings.trace_retention_days)
                s.execute(delete(RequestTrace).where(RequestTrace.created_at < cutoff))
                for row in s.scalars(
                    select(WorkflowRun).where(WorkflowRun.status.in_(["queued", "running"]))
                ):
                    row.status = "failed"
                    row.outputs = {"files": [], "summary": "interrupted: the server restarted"}
        except Exception:
            log.exception("could not clean up interrupted workflow runs")

    app = FastAPI(title="analyst-agent", version=analyst.__version__, lifespan=lifespan)

    def store_trace(row: RequestTrace) -> None:
        with services.session_factory() as s:
            s.add(row)

    def store_workflow_trace(rid: str, kid: str, wtype: str, result: WorkflowResult) -> None:
        """A workflow runs after its POST has returned, so it gets its own trace (same
        request id): a root span and one span per step, laid end to end."""
        spans, t = [], 0
        for st in result.steps:
            attrs: dict[str, Any] = {"kind": st.kind}
            if st.cost_usd is not None:
                attrs["cost_usd"] = float(st.cost_usd)
            if st.error:
                attrs["error"] = st.error.splitlines()[-1][:200]
            spans.append(obs.Span(f"step {st.name}", t, st.ms, attrs).as_dict())
            t += st.ms
        root = obs.Span(
            f"workflow {wtype}", 0, t, {"run_id": result.run_id, "status": result.status}
        )
        try:
            store_trace(
                RequestTrace(
                    request_id=rid,
                    method="RUN",
                    route=f"workflow {wtype}",
                    status_code=200 if result.status == "succeeded" else 500,
                    ms=t,
                    api_key_id=kid,
                    spans=[root.as_dict(), *spans],
                )
            )
        except Exception:
            log.exception("could not store the workflow trace")

    app.add_middleware(TraceMiddleware, store=store_trace)

    if not keys:
        log.warning("API_KEYS is empty: the API is open to anyone who can reach it")

    # -- guards --------------------------------------------------------------------------

    def caller(request: Request) -> str:
        """Authenticate and apply the per-key request limit. Returns the caller's id."""
        if keys:
            kid = match_key(request.headers.get("x-api-key"), keys)
            if kid is None:
                raise HTTPException(401, "Missing or invalid API key (send it as X-API-Key).")
        else:
            host = request.client.host if request.client else "unknown"
            kid = "ip-" + key_id(host)[:9]
        request.state.key_id = kid
        wait = general.hit(kid)
        if wait is not None:
            raise HTTPException(
                429, "Too many requests.", headers={"Retry-After": str(int(wait) + 1)}
            )
        return kid

    def spent_today() -> Decimal:
        with services.session_factory() as s:
            since = _today_utc()
            asks = s.scalar(
                select(func.coalesce(func.sum(AskRun.cost_usd), 0)).where(
                    AskRun.created_at >= since
                )
            )
            flows = s.scalar(
                select(func.coalesce(func.sum(WorkflowRun.cost_usd), 0)).where(
                    WorkflowRun.created_at >= since
                )
            )
        return Decimal(asks or 0) + Decimal(flows or 0)

    def guard_model_call(kid: str) -> None:
        """Before anything that calls the model: the daily $ cap, then the hourly per-key cap
        (a call the cap refuses doesn't use up an hourly slot). Blocking: call it off the loop."""
        if services.real_model:
            spent = spent_today()
            if spent >= Decimal(str(settings.daily_spend_cap_usd)):
                raise HTTPException(
                    429,
                    f"Today's model spend cap (${settings.daily_spend_cap_usd:.2f}) is reached; "
                    "it resets at 00:00 UTC.",
                )
        wait = model_calls.hit(kid)
        if wait is not None:
            raise HTTPException(
                429,
                f"Model-call limit reached ({settings.model_calls_per_hour} per hour).",
                headers={"Retry-After": str(int(wait) + 1)},
            )

    def toolbox() -> ToolBox:
        return ToolBox(
            session_factory=services.session_factory,
            prices=services.prices,
            universe_path=services.universe_path,
            embedder=services.embedder(),
        )

    # -- public --------------------------------------------------------------------------

    @app.get("/health")
    def health() -> dict[str, Any]:
        try:
            with services.session_factory() as s:
                s.execute(text("select 1"))
            db = "ok"
        except Exception:
            db = "down"
        return {"status": "ok", "db": db, "version": analyst.__version__}

    @app.get("/config")
    def config() -> dict[str, Any]:
        return {
            "auth_required": bool(keys),
            "llm_mode": settings.llm_mode,
            "examples": services.examples,
            "version": analyst.__version__,
            "daily_spend_cap_usd": settings.daily_spend_cap_usd,
        }

    # -- data ------------------------------------------------------------------------------

    @app.get("/companies")
    def companies(_: str = Depends(caller)) -> list[dict[str, Any]]:
        with services.session_factory() as s:
            texts = (
                select(Filing.cik, func.count().label("n"))
                .join(FilingText, FilingText.accession == Filing.accession)
                .group_by(Filing.cik)
                .subquery()
            )
            rows = s.execute(
                select(Company, func.coalesce(texts.c.n, 0))
                .outerjoin(texts, texts.c.cik == Company.cik)
                .order_by(Company.ticker)
            ).all()
        return [
            {
                "ticker": c.ticker,
                "name": c.name,
                "cik": c.cik,
                "sector": c.sic_description,
                "indexed_filings": int(n),
            }
            for c, n in rows
        ]

    # -- ask ---------------------------------------------------------------------------------

    @app.post("/ask")
    async def ask(body: AskIn, request: Request, kid: str = Depends(caller)) -> StreamingResponse:
        question = body.question.strip()
        try:
            llm: LLMClient = services.llm_for(question)
        except LLMUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc
        await asyncio.to_thread(guard_model_call, kid)
        rid = obs.request_id_var.get() or ""
        tracer = obs.tracer_var.get()
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[tuple[str, Any] | None] = asyncio.Queue()
        gone = threading.Event()  # the client disconnected: stop calling the model
        spent = [Decimal(0)]  # running cost of the calls made, even if the run fails

        def put(item: tuple[str, Any] | None) -> None:
            loop.call_soon_threadsafe(queue.put_nowait, item)

        def on_event(e: LLMCall | Step) -> None:
            if isinstance(e, LLMCall):
                spent[0] += capped_cost_usd(
                    e.model,
                    e.input_tokens,
                    e.output_tokens,
                    e.cache_write_tokens,
                    e.cache_read_tokens,
                )
            if gone.is_set():
                raise ClientGone("the client disconnected")
            if tracer is not None:
                end = tracer.now_ms()
                if isinstance(e, Step):
                    tracer.add(f"tool {e.tool}", end - e.ms, e.ms, error=e.error)
                else:
                    tracer.add(
                        "llm",
                        end - e.ms,
                        e.ms,
                        model=e.model,
                        input_tokens=e.input_tokens,
                        output_tokens=e.output_tokens,
                    )
            if isinstance(e, Step):
                put(("step", e.model_dump(mode="json")))
            else:
                put(("llm", e.model_dump(mode="json")))

        def work() -> None:
            t0 = time.perf_counter()
            answer: Answer | None = None
            error: str | None = None
            status = "error"
            try:
                answer = run_agent(question, llm, toolbox(), on_event=on_event)
                status = _status(answer)
            except ClientGone:
                status, error = "cancelled", "the client disconnected; the run was stopped"
            except Exception as exc:
                log.exception("ask failed")
                error = f"{type(exc).__name__}: {exc}"
            ms = int((time.perf_counter() - t0) * 1000)
            # The trace's own cost when every call had a price; else the running total, which
            # prices unknown models at the highest known rates (so the cap still counts them).
            known = answer.trace.usage.cost_usd if answer is not None else None
            cost = known if known is not None else spent[0]
            run_id = None
            try:
                with services.session_factory() as s:
                    row = AskRun(
                        request_id=rid,
                        api_key_id=kid,
                        question=question,
                        status=status,
                        answer=None if answer is None else answer.model_dump(mode="json"),
                        error=error,
                        cost_usd=cost,
                        ms=ms,
                    )
                    s.add(row)
                    s.flush()
                    run_id = row.id
            except Exception:
                log.exception("could not store the ask run")
            if answer is not None:
                log.info(
                    "answered",
                    extra={
                        "run_id": run_id,
                        "cost_usd": answer.trace.usage.cost_usd,
                        "llm_calls": answer.trace.usage.llm_calls,
                        "tool_calls": len(answer.trace.steps),
                        "refused": answer.refused,
                        "ms": ms,
                    },
                )
                put(("answer", {"run_id": run_id, **answer.model_dump(mode="json")}))
            else:
                put(("error", {"run_id": run_id, "detail": "The agent failed: " + str(error)}))
            put(None)

        ctx = contextvars.copy_context()
        work_future = loop.run_in_executor(services.executor, ctx.run, work)

        async def stream() -> AsyncIterator[str]:
            done = False
            try:
                yield sse("start", {"request_id": rid, "question": question})
                while True:
                    try:
                        item = await asyncio.wait_for(queue.get(), timeout=15)
                    except TimeoutError:
                        yield ": keep-alive\n\n"  # proxies drop idle streams
                        continue
                    if item is None:
                        break
                    yield sse(*item)
                done = True
                await work_future
            finally:
                if not done:  # cancelled: the client went away mid-run
                    gone.set()

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/runs")
    def runs(
        _: str = Depends(caller), limit: int = Query(50, ge=1, le=200)
    ) -> list[dict[str, Any]]:
        with services.session_factory() as s:
            rows = s.scalars(select(AskRun).order_by(AskRun.id.desc()).limit(limit)).all()
            return [
                {
                    "id": r.id,
                    "question": r.question,
                    "status": r.status,
                    "cost_usd": _money(r.cost_usd),
                    "ms": r.ms,
                    "citations": len((r.answer or {}).get("citations", [])),
                    "created_at": r.created_at,
                }
                for r in rows
            ]

    @app.get("/runs/{run_id}")
    def run_detail(run_id: int, _: str = Depends(caller)) -> dict[str, Any]:
        with services.session_factory() as s:
            r = s.get(AskRun, run_id)
            if r is None:
                raise HTTPException(404, "No such run.")
            return {
                "id": r.id,
                "request_id": r.request_id,
                "question": r.question,
                "status": r.status,
                "answer": r.answer,
                "error": r.error,
                "cost_usd": _money(r.cost_usd),
                "ms": r.ms,
                "created_at": r.created_at,
            }

    # -- workflows -----------------------------------------------------------------------

    def workflow_view(r: WorkflowRun) -> dict[str, Any]:
        outputs = r.outputs or {}
        files = [Path(f).name for f in outputs.get("files", [])]
        steps = (r.trace or {}).get("steps", [])
        return {
            "id": r.id,
            "type": r.type,
            "inputs": r.inputs,
            "status": r.status,
            "summary": outputs.get("summary"),
            "cost_usd": _money(r.cost_usd),
            "ms": sum(int(st.get("ms", 0)) for st in steps),
            "steps": steps,
            "files": [{"name": f, "url": f"/workflows/{r.id}/files/{f}"} for f in files],
            "created_at": r.created_at,
        }

    @app.post("/workflows/{wtype}", status_code=202)
    def start_workflow(wtype: str, body: WorkflowIn, kid: str = Depends(caller)) -> dict[str, Any]:
        if wtype not in WORKFLOWS:
            raise HTTPException(404, f"Unknown workflow {wtype!r}; one of {sorted(WORKFLOWS)}.")
        wf = WORKFLOWS[wtype]()
        raw: dict[str, Any] = {"ticker": body.ticker}
        if body.peers and wtype == "comps":
            raw["peers"] = body.peers
        try:
            inputs = wf.Inputs.model_validate(raw)
        except ValidationError as exc:
            raise HTTPException(422, exc.errors(include_url=False)) from exc
        llm = None
        if wtype in NEEDS_MODEL:
            try:
                llm = services.workflow_llm()
            except LLMUnavailable as exc:
                raise HTTPException(503, str(exc)) from exc
            guard_model_call(kid)  # a sync route: FastAPI runs it in a thread
        rid = obs.request_id_var.get() or ""
        ctx = Context(
            session_factory=services.session_factory,
            prices=services.prices,
            universe_path=services.universe_path,
            out_dir=settings.output_dir,  # replaced below once the run id is known
            llm=llm,
            embedder=services.embedder() if llm is not None else None,
        )
        run_id = wf.start(inputs, ctx, status="queued")
        ctx.out_dir = settings.output_dir / f"run-{run_id}"

        def work() -> None:
            try:
                result = wf.run(inputs, ctx, run_id=run_id)
            except Exception:
                log.exception("workflow crashed", extra={"run_id": run_id})
                return
            store_workflow_trace(rid, kid, wtype, result)

        services.executor.submit(contextvars.copy_context().run, work)
        return {"id": run_id, "status": "queued", "url": f"/workflows/{run_id}"}

    @app.get("/workflows")
    def workflows(
        _: str = Depends(caller), limit: int = Query(50, ge=1, le=200)
    ) -> list[dict[str, Any]]:
        with services.session_factory() as s:
            rows = s.scalars(select(WorkflowRun).order_by(WorkflowRun.id.desc()).limit(limit))
            return [workflow_view(r) for r in rows]

    @app.get("/workflows/{run_id}")
    def workflow(run_id: int, _: str = Depends(caller)) -> dict[str, Any]:
        with services.session_factory() as s:
            r = s.get(WorkflowRun, run_id)
            if r is None:
                raise HTTPException(404, "No such workflow run.")
            return workflow_view(r)

    @app.get("/workflows/{run_id}/files/{name}")
    def workflow_file(run_id: int, name: str, _: str = Depends(caller)) -> FileResponse:
        with services.session_factory() as s:
            r = s.get(WorkflowRun, run_id)
            files = [Path(f) for f in ((r.outputs or {}).get("files", []) if r else [])]
        match = [f for f in files if f.name == name]  # only files the run itself recorded
        if not match or not match[0].is_file():
            raise HTTPException(404, "No such file for this run.")
        return FileResponse(match[0], filename=name)

    # -- citations -----------------------------------------------------------------------

    @app.get("/citations/resolve")
    def resolve_citation(
        _: str = Depends(caller),
        accession: str | None = None,
        char_start: int | None = Query(None, ge=0),
        char_end: int | None = Query(None, ge=0),
        text_sha256: str | None = None,
        fact_id: int | None = None,
    ) -> dict[str, Any]:
        """A filing span (accession + char_start + char_end) or an XBRL fact (fact_id)."""
        with services.session_factory() as s:
            if fact_id is not None:
                fact = s.get(Fact, fact_id)
                if fact is None:
                    raise HTTPException(404, "No such fact.")
                filing = s.get(Filing, fact.accession)
                company = s.get(Company, fact.cik)
                return {
                    "kind": "fact",
                    "fact_id": fact.id,
                    "ticker": company.ticker if company else None,
                    "company": company.name if company else None,
                    "concept": fact.concept,
                    "label": fact.label,
                    "value": str(fact.value),
                    "unit": fact.unit,
                    "period_start": fact.period_start,
                    "period_end": fact.period_end,
                    "form": fact.form,
                    "accession": fact.accession,
                    "filed_at": filing.filed_at if filing else None,
                    "sec_url": filing.url if filing else None,
                    "filing_index_url": _index_url(fact.cik, fact.accession),
                }
            if accession is None or char_start is None or char_end is None:
                raise HTTPException(422, "Give accession, char_start and char_end, or fact_id.")
            if char_end <= char_start or char_end - char_start > 20_000:
                raise HTTPException(422, "Bad span.")
            row = s.execute(
                select(
                    func.substr(
                        FilingText.text,
                        max(0, char_start - CONTEXT_CHARS) + 1,
                        char_end - max(0, char_start - CONTEXT_CHARS) + CONTEXT_CHARS,
                    ),
                    func.length(FilingText.text),
                ).where(FilingText.accession == accession)
            ).one_or_none()
            if row is None:
                raise HTTPException(404, "No stored text for this filing.")
            window, length = row
            if char_end > length:
                raise HTTPException(404, "The span is past the end of the filing text.")
            lead = char_start - max(0, char_start - CONTEXT_CHARS)
            cited = window[lead : lead + (char_end - char_start)]
            filing = s.get(Filing, accession)
            company = s.get(Company, filing.cik) if filing else None
            section = s.scalar(
                select(FilingSection)
                .where(
                    FilingSection.accession == accession,
                    FilingSection.char_start <= char_start,
                    FilingSection.char_end >= char_end,
                )
                .order_by(FilingSection.char_start.desc())
                .limit(1)
            )
        return {
            "kind": "filing",
            "accession": accession,
            "char_start": char_start,
            "char_end": char_end,
            "text": cited,
            "before": window[:lead],
            "after": window[lead + len(cited) :],
            "verified": None if text_sha256 is None else text_hash(cited) == text_sha256,
            "ticker": company.ticker if company else None,
            "company": company.name if company else None,
            "form": filing.form if filing else None,
            "filed_at": filing.filed_at if filing else None,
            "section": section.section if section else None,
            "sec_url": filing.url if filing else None,
            "filing_index_url": _index_url(filing.cik, accession) if filing else None,
        }

    # -- admin ---------------------------------------------------------------------------

    @app.get("/admin/stats")
    def stats(_: str = Depends(caller), days: int = Query(14, ge=1, le=90)) -> dict[str, Any]:
        since = _today_utc() - dt.timedelta(days=days - 1)
        with services.session_factory() as s:
            day = func.date_trunc("day", AskRun.created_at)
            per_day = s.execute(
                select(
                    day,
                    func.count(),
                    func.coalesce(func.sum(AskRun.cost_usd), 0),
                    func.percentile_cont(0.95).within_group(AskRun.ms),
                )
                .where(AskRun.created_at >= since)
                .group_by(day)
                .order_by(day)
            ).all()
            wday = func.date_trunc("day", WorkflowRun.created_at)
            wf_day: dict[Any, Any] = dict(
                s.execute(
                    select(wday, func.coalesce(func.sum(WorkflowRun.cost_usd), 0))
                    .where(WorkflowRun.created_at >= since)
                    .group_by(wday)
                ).all()
            )
            totals = s.execute(
                select(
                    func.count(),
                    func.percentile_cont(0.5).within_group(AskRun.ms),
                    func.percentile_cont(0.95).within_group(AskRun.ms),
                    func.coalesce(func.sum(AskRun.cost_usd), 0),
                ).where(AskRun.created_at >= since)
            ).one()
            statuses = dict(
                s.execute(
                    select(AskRun.status, func.count())
                    .where(AskRun.created_at >= since)
                    .group_by(AskRun.status)
                ).all()
            )
            wf_total = s.scalar(
                select(func.coalesce(func.sum(WorkflowRun.cost_usd), 0)).where(
                    WorkflowRun.created_at >= since
                )
            )
        days_out = {}
        for d, n, cost, p95 in per_day:
            days_out[d.date().isoformat()] = {
                "queries": n,
                "ask_cost_usd": float(cost),
                "p95_ms": None if p95 is None else int(p95),
                "workflow_cost_usd": 0.0,
            }
        for d, cost in wf_day.items():
            entry = days_out.setdefault(
                d.date().isoformat(),
                {"queries": 0, "ask_cost_usd": 0.0, "p95_ms": None, "workflow_cost_usd": 0.0},
            )
            entry["workflow_cost_usd"] = float(cost)
        n, p50, p95, ask_cost = totals
        return {
            "window_days": days,
            "llm_mode": settings.llm_mode,
            "queries": n,
            "by_status": statuses,
            "p50_ms": None if p50 is None else int(p50),
            "p95_ms": None if p95 is None else int(p95),
            "spend_usd": float(ask_cost) + float(wf_total or 0),
            "spend_today_usd": float(spent_today()),
            "daily_spend_cap_usd": settings.daily_spend_cap_usd,
            "days": [{"day": k, **v} for k, v in sorted(days_out.items())],
            "eval_baseline": _eval_baseline(settings.eval_summary),
        }

    @app.get("/admin/traces")
    def traces(
        _: str = Depends(caller), limit: int = Query(50, ge=1, le=200)
    ) -> list[dict[str, Any]]:
        with services.session_factory() as s:
            rows = s.scalars(select(RequestTrace).order_by(RequestTrace.id.desc()).limit(limit))
            return [
                {
                    "request_id": r.request_id,
                    "method": r.method,
                    "route": r.route,
                    "status_code": r.status_code,
                    "ms": r.ms,
                    "spans": r.spans,
                    "created_at": r.created_at,
                }
                for r in rows
            ]

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            {"detail": exc.detail, "request_id": obs.request_id_var.get()},
            status_code=exc.status_code,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            {"detail": jsonable_encoder(exc.errors()), "request_id": obs.request_id_var.get()},
            status_code=422,
        )

    # The built web UI (hash routes, so no path clashes with the API).
    if settings.web_dist.is_dir():
        app.mount("/", StaticFiles(directory=settings.web_dist, html=True), name="web")

    return app


def _index_url(cik: int, accession: str) -> str:
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/"


def _eval_baseline(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None
    return body if isinstance(body, dict) else None
