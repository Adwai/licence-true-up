"""
Settings for the whole app.

Values come from (in this order of priority):
  1. "overrides" passed in code (for example the Failure Simulation page)
  2. environment variables / the .env file
  3. Streamlit Cloud secrets (only API keys)
  4. the defaults written below

Keeping every setting in ONE place makes the project easy to explain:
"if you want to change a limit, look in config/settings.py or .env".
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, asdict, replace
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

# Folder that contains app.py (the project root)
ROOT_DIR = Path(__file__).resolve().parent.parent

# Read the .env file if it exists (it is git-ignored, so it never reaches GitHub)
load_dotenv(ROOT_DIR / ".env")


def _secret(name: str) -> str:
    """Read an API key from env vars, or from Streamlit secrets when deployed."""
    value = os.getenv(name, "")
    if value:
        return value
    try:  # Streamlit is only available when running the web app
        import streamlit as st

        return str(st.secrets.get(name, ""))
    except Exception:
        return ""


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # ---- LLM ----
    llm_provider: str = "mock"  # mock | gemini | anthropic
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-opus-5-5"

    # ---- storage paths ----
    data_dir: Path = ROOT_DIR / "data"
    db_path: Path = ROOT_DIR / "data" / "licence.db"
    checkpoint_db_path: Path = ROOT_DIR / "data" / "checkpoints.db"
    log_dir: Path = ROOT_DIR / "logs"
    reports_dir: Path = ROOT_DIR / "reports"

    # ---- business rules ----
    as_of: date = field(default_factory=date.today)  # the "audit date"
    inactive_days: int = 90  # no login for this many days = inactive
    buffer_percent: float = 5.0  # safety buffer kept when calculating savings
    renewal_alert_days: int = 60  # "approaching renewal" window

    # ---- concurrency limits ----
    max_concurrent_products: int = 3
    max_concurrent_tool_calls: int = 3
    max_concurrent_llm_calls: int = 2

    # ---- reliability limits ----
    tool_timeout_seconds: float = 3.0
    tool_retries: int = 2  # extra attempts after the first one
    llm_timeout_seconds: float = 30.0
    llm_retries: int = 2
    backoff_base_seconds: float = 0.5  # wait 0.5s, then 1s, then 2s ...
    max_steps: int = 12  # max graph steps per product (step limit)
    max_loops: int = 1  # max times the supervisor may send work back (loop limit)
    product_timeout_seconds: float = 90.0  # time limit per product
    workflow_timeout_seconds: float = 600.0  # time limit for the whole audit

    # ---- failure simulation switches ----
    simulate_usage_mcp_down: bool = False
    simulate_malformed_llm: bool = False
    simulate_llm_rate_limit: bool = False
    simulate_crash_product: str = ""  # product name; the job crashes while analysing it

    # ------------------------------------------------------------------
    @property
    def buffer_fraction(self) -> float:
        return self.buffer_percent / 100.0

    def with_overrides(self, **changes) -> "Settings":
        """Return a copy of the settings with some values changed."""
        clean = {k: v for k, v in changes.items() if k in self.__dataclass_fields__}
        return replace(self, **clean)

    def to_public_dict(self) -> dict:
        """Settings as a dict WITHOUT secrets (safe to store or show)."""
        data = asdict(self)
        data.pop("gemini_api_key", None)
        data.pop("anthropic_api_key", None)
        return {k: (str(v) if isinstance(v, (Path, date)) else v) for k, v in data.items()}


def load_settings(**overrides) -> Settings:
    """Build Settings from the environment, then apply overrides."""
    as_of_text = os.getenv("AS_OF_DATE", "").strip()
    data_dir = Path(os.getenv("DATA_DIR", str(ROOT_DIR / "data")))
    base = Settings(
        llm_provider=os.getenv("LLM_PROVIDER", "mock").strip().lower() or "mock",
        gemini_api_key=_secret("GEMINI_API_KEY"),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        anthropic_api_key=_secret("ANTHROPIC_API_KEY"),
        anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5"),
        data_dir=data_dir,
        db_path=data_dir / "licence.db",
        checkpoint_db_path=data_dir / "checkpoints.db",
        log_dir=Path(os.getenv("LOG_DIR", str(ROOT_DIR / "logs"))),
        reports_dir=Path(os.getenv("REPORTS_DIR", str(ROOT_DIR / "reports"))),
        as_of=date.fromisoformat(as_of_text) if as_of_text else date.today(),
        inactive_days=_int("INACTIVE_DAYS", 90),
        buffer_percent=_float("BUFFER_PERCENT", 5.0),
        renewal_alert_days=_int("RENEWAL_ALERT_DAYS", 60),
        max_concurrent_products=_int("MAX_CONCURRENT_PRODUCTS", 3),
        max_concurrent_tool_calls=_int("MAX_CONCURRENT_TOOL_CALLS", 3),
        max_concurrent_llm_calls=_int("MAX_CONCURRENT_LLM_CALLS", 2),
        tool_timeout_seconds=_float("TOOL_TIMEOUT_SECONDS", 3.0),
        tool_retries=_int("TOOL_RETRIES", 2),
        llm_timeout_seconds=_float("LLM_TIMEOUT_SECONDS", 30.0),
        llm_retries=_int("LLM_RETRIES", 2),
        max_steps=_int("MAX_STEPS", 12),
        max_loops=_int("MAX_LOOPS", 1),
        product_timeout_seconds=_float("PRODUCT_TIMEOUT_SECONDS", 90.0),
        workflow_timeout_seconds=_float("WORKFLOW_TIMEOUT_SECONDS", 600.0),
        simulate_usage_mcp_down=_bool("SIMULATE_USAGE_MCP_DOWN"),
        simulate_malformed_llm=_bool("SIMULATE_MALFORMED_LLM"),
        simulate_llm_rate_limit=_bool("SIMULATE_LLM_RATE_LIMIT"),
        simulate_crash_product=os.getenv("SIMULATE_CRASH_PRODUCT", "").strip(),
    )
    return base.with_overrides(**overrides)
