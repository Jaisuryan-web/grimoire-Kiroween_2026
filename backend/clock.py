"""Injectable clock. DEMO_FIXED_CLOCK=1 gives a deterministic 1-second tick per call."""
import threading
from datetime import datetime, timedelta, timezone

from backend.config import settings

_BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)
_tick = 0
_lock = threading.Lock()


def now() -> str:
    """ISO-8601 UTC timestamp (fixed tick or wall clock)."""
    global _tick
    if settings().demo_fixed_clock:
        with _lock:
            _tick += 1
            return (_BASE + timedelta(seconds=_tick)).isoformat()
    return datetime.now(timezone.utc).isoformat()


def reset() -> None:
    """Restart the fixed clock (seeding, tests)."""
    global _tick
    with _lock:
        _tick = 0


def minutes_between(a: str, b: str) -> float:
    return (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() / 60
