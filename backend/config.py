"""Environment settings. Read fresh on every call so tests can change env."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _flag(name: str, default: str = "0") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class Settings:
    llm_mode: str
    llm_base_url: str
    llm_model: str
    llm_api_key: str
    groq_base_url: str
    groq_model: str
    groq_api_key: str
    live_enabled: bool
    live_max_ksis: int
    live_runs_per_ip_hour: int
    live_runs_per_day: int
    record: bool
    db_path: str
    demo_seed: bool
    demo_fixed_clock: bool
    demo_fixtures: bool
    max_ksis: int
    token_budget: int
    groq_tpm: int
    replay_step_delay: float
    replay_cache: Path


def settings() -> Settings:
    """Return current settings from the environment."""
    return Settings(
        llm_mode=os.getenv("LLM_MODE", "replay"),
        llm_base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
        llm_model=os.getenv("LLM_MODEL", "qwen2.5-coder:7b"),
        llm_api_key=os.getenv("LLM_API_KEY", "ollama"),
        groq_base_url=os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
        groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        live_enabled=_flag("LIVE_ENABLED"),
        live_max_ksis=int(os.getenv("LIVE_MAX_KSIS", "8")),
        live_runs_per_ip_hour=int(os.getenv("LIVE_RUNS_PER_IP_HOUR", "1")),
        live_runs_per_day=int(os.getenv("LIVE_RUNS_PER_DAY", "10")),
        record=_flag("RECORD"),
        db_path=os.getenv("DB_PATH", str(ROOT / "grimoire.db")),
        demo_seed=_flag("DEMO_SEED", "1"),
        demo_fixed_clock=_flag("DEMO_FIXED_CLOCK", "1"),
        demo_fixtures=_flag("DEMO_FIXTURES", "1"),
        max_ksis=int(os.getenv("MAX_KSIS", "40")),
        token_budget=int(os.getenv("TOKEN_BUDGET", "120000")),
        groq_tpm=int(os.getenv("GROQ_TPM", "8000")),
        replay_step_delay=float(os.getenv("REPLAY_STEP_DELAY", "0.5")),
        replay_cache=Path(os.getenv("REPLAY_CACHE", str(ROOT / "demo" / "replay_cache.json"))),
    )
