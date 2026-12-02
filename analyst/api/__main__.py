"""Run the API: `uv run python -m analyst.api [--host 0.0.0.0] [--port 8000]`."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence


def main(argv: Sequence[str] | None = None) -> int:  # pragma: no cover - server entry point
    import uvicorn

    from analyst.api.app import create_app
    from analyst.api.obs import configure_logging
    from analyst.api.services import build_services
    from analyst.config import get_settings

    ap = argparse.ArgumentParser(prog="python -m analyst.api")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = ap.parse_args(argv)
    settings = get_settings()
    configure_logging(settings.log_json)
    app = create_app(build_services(settings))
    uvicorn.run(app, host=args.host, port=args.port, log_config=None, proxy_headers=True)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
