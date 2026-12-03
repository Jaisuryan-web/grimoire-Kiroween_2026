from backend import live


def _enable(monkeypatch, per_ip=1, per_day=2):
    monkeypatch.setenv("LIVE_ENABLED", "1")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("LIVE_RUNS_PER_IP_HOUR", str(per_ip))
    monkeypatch.setenv("LIVE_RUNS_PER_DAY", str(per_day))


def test_disabled_without_key(monkeypatch):
    monkeypatch.setenv("LIVE_ENABLED", "1")
    monkeypatch.setenv("GROQ_API_KEY", "")
    assert live.try_consume("1.1.1.1") == (False, "GROQ_API_KEY not set")


def test_per_ip_cap(monkeypatch):
    _enable(monkeypatch, per_ip=1, per_day=10)
    assert live.try_consume("1.1.1.1") == (True, None)
    ok, reason = live.try_consume("1.1.1.1")
    assert not ok and "per IP" in reason
    assert live.try_consume("2.2.2.2")[0]


def test_daily_cap(monkeypatch):
    _enable(monkeypatch, per_ip=5, per_day=2)
    assert live.try_consume("a")[0] and live.try_consume("b")[0]
    ok, reason = live.try_consume("c")
    assert not ok and "daily" in reason
    assert live.status()["runs_left_today"] == 0


def test_post_rate_limit():
    assert all(live.post_allowed("x") for _ in range(live.POSTS_PER_MINUTE))
    assert not live.post_allowed("x")
