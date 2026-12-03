"""Live-run caps (in-memory): per-IP per hour, per day, and LIVE_MAX_KSIS. Plus a general POST rate limit."""
import threading
import time
from collections import defaultdict, deque
from datetime import date

from backend.config import settings

_lock = threading.Lock()
_ip_runs: dict[str, deque] = defaultdict(deque)
_day = {"date": date.today(), "count": 0}
_posts: dict[str, deque] = defaultdict(deque)
POSTS_PER_MINUTE = 10


def _prune(q: deque, window: float, now: float) -> None:
    while q and now - q[0] > window:
        q.popleft()


def _roll_day() -> None:
    if _day["date"] != date.today():
        _day.update(date=date.today(), count=0)


def status() -> dict:
    s = settings()
    with _lock:
        _roll_day()
        left = max(0, s.live_runs_per_day - _day["count"])
    enabled = s.live_enabled and bool(s.groq_api_key)
    reason = None if enabled else ("LIVE_ENABLED=0" if not s.live_enabled else "GROQ_API_KEY not set")
    if enabled and not left:
        reason = "daily live-run limit reached"
    return {"enabled": enabled, "runs_left_today": left if enabled else 0, "provider": "groq",
            "model": s.groq_model, "max_ksis": s.live_max_ksis, "reason": reason}


def try_consume(ip: str) -> tuple[bool, str | None]:
    """Reserve one live run for this IP, or return the reason it is refused."""
    s = settings()
    st = status()
    if not st["enabled"] or st["reason"]:
        return False, st["reason"]
    now = time.monotonic()
    with _lock:
        q = _ip_runs[ip]
        _prune(q, 3600, now)
        if len(q) >= s.live_runs_per_ip_hour:
            return False, "live-run limit per IP per hour reached"
        q.append(now)
        _day["count"] += 1
    return True, None


def post_allowed(ip: str) -> bool:
    now = time.monotonic()
    with _lock:
        q = _posts[ip]
        _prune(q, 60, now)
        if len(q) >= POSTS_PER_MINUTE:
            return False
        q.append(now)
        return True


def reset() -> None:
    with _lock:
        _ip_runs.clear()
        _posts.clear()
        _day.update(date=date.today(), count=0)
