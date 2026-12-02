"""Settings loaded from the environment and `.env` (see `.env.example`)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://analyst:analyst@localhost:5433/analyst"
    # SEC fair access: a real name + contact email. Required for any live EDGAR request.
    sec_user_agent: str = ""
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-sonnet-5-5"
    data_dir: Path = Path("data")
    # Part 2: cross-encoder rerank of fused search results (slower; needs the ml extra).
    rerank: bool = False
    # Part 3: agent. Effort for the tool loop (low | medium | high | xhigh | max).
    agent_effort: str = "medium"

    # Part 6: the API.
    # Comma-separated API keys (sent as `X-API-Key`). Empty: auth is off (local use only).
    api_keys: SecretStr = SecretStr("")
    rate_limit_per_minute: int = 60  # every request, per key
    model_calls_per_hour: int = 30  # requests that call the model (/ask, LLM workflows), per key
    # Stop calling the model once today's (UTC) spend on asks + workflows reaches this.
    daily_spend_cap_usd: float = 5.0
    # "anthropic": the real model. "replay": answer only the recorded smoke-eval questions
    # from `replay_path`, with no key (CI's browser test and offline demos).
    llm_mode: str = "anthropic"
    replay_path: Path = Path("evals/recordings/smoke.json")
    prices_path: Path | None = None  # default: data/prices.csv; the seed DB uses its own
    output_dir: Path = Path("output/api")  # workflow files
    web_dist: Path = Path("web/dist")  # the built UI, served at /
    eval_summary: Path = Path("evals/baseline/summary.json")
    log_json: bool = True
    # Proxies whose X-Forwarded-For is trusted. Render's edge needs "*"; locally, only loopback.
    forwarded_allow_ips: str = "127.0.0.1"
    trace_retention_days: int = 30  # request traces older than this are deleted at startup

    @field_validator("database_url")
    @classmethod
    def _psycopg3(cls, v: str) -> str:
        """Hosts (Render, Heroku) hand out `postgres://` / `postgresql://` URLs, which
        SQLAlchemy reads as psycopg2; this project installs psycopg 3."""
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix) :]
        return v

    @property
    def api_key_list(self) -> list[str]:
        return [k.strip() for k in self.api_keys.get_secret_value().split(",") if k.strip()]

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def universe_csv(self) -> Path:
        return self.data_dir / "universe.csv"

    @property
    def prices_csv(self) -> Path:
        return self.data_dir / "prices.csv"


@lru_cache
def get_settings() -> Settings:
    return Settings()
