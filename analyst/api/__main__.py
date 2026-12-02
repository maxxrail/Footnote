"""Run the API.

    uv run python -m analyst.api                        # http://127.0.0.1:8000
    python -m analyst.api --host 0.0.0.0 --migrate --seed-if-empty   # the Docker image

--migrate        apply Alembic migrations first (`alembic upgrade head`)
--seed-if-empty  if the database has no companies, load the 4-company eval seed corpus
                 (committed fixtures, no SEC calls; BGE vectors pre-computed)
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from collections.abc import Sequence
from pathlib import Path

log = logging.getLogger("analyst.api")


def migrate() -> None:  # pragma: no cover - needs the real alembic.ini and DB
    from alembic import command
    from alembic.config import Config

    ini = Path(__file__).resolve().parents[2] / "alembic.ini"
    command.upgrade(Config(str(ini)), "head")


def seed_if_empty() -> None:  # pragma: no cover - exercised by the Docker build in CI
    from sqlalchemy import func, select

    from analyst.db.models import Company
    from analyst.db.session import session_scope
    from analyst.evals.seed import seed

    with session_scope() as s:
        n = s.scalar(select(func.count()).select_from(Company)) or 0
    if n:
        log.info("database has data; not seeding", extra={"companies": n})
        return
    log.info("empty database: loading the eval seed corpus (AAPL, MSFT, NVDA, JPM)")
    r = seed()
    log.info("seeded", extra={"facts": r.facts, "chunks": r.chunks, "embedded": r.embedded})


def main(argv: Sequence[str] | None = None) -> int:  # pragma: no cover - server entry point
    import uvicorn

    from analyst.api.app import create_app
    from analyst.api.obs import configure_logging
    from analyst.api.services import build_services
    from analyst.config import get_settings

    ap = argparse.ArgumentParser(prog="python -m analyst.api")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    ap.add_argument("--migrate", action="store_true")
    ap.add_argument("--seed-if-empty", action="store_true")
    args = ap.parse_args(argv)
    settings = get_settings()
    configure_logging(settings.log_json)
    if args.migrate:
        migrate()
        configure_logging(settings.log_json)  # alembic's fileConfig replaces the handlers
    if args.seed_if_empty:
        seed_if_empty()
    app = create_app(build_services(settings))
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_config=None,
        proxy_headers=True,
        forwarded_allow_ips=settings.forwarded_allow_ips,
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
