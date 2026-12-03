"""CLI: run a spec, write anchors, benchmark baseline vs GRIMOIRE.

  python -m backend.cli run --spec auth            # uses LLM_MODE (local|cloud|replay); RECORD=1 records
  python -m backend.cli anchors                    # replay both demo specs on a fresh DB -> demo/anchors.json
  python -m backend.cli benchmark --spec auth --runs 3
"""
import argparse
import json
import logging
import os
import statistics
import tempfile
import time
from datetime import datetime, timezone

from backend import baseline, clock, db, ledger, llm, scheduler, service
from backend.config import settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("grimoire.cli")
FIELDS = ("violations_remaining", "conflicts", "conflicts_resolved", "requirements_covered", "llm_calls",
          "tokens", "seconds")


def _fresh_db() -> str:
    path = os.path.join(tempfile.mkdtemp(prefix="grimoire-"), "run.db")
    db.init_schema(path, fresh=True)
    clock.reset()
    return path


def cmd_run(spec: str, max_ksis: int | None) -> None:
    db.init_schema()
    mode = settings().llm_mode
    s = service.create_session(spec, mode)
    m = scheduler.run_session(s["id"], max_ksis, delay=0)
    print(json.dumps({"session": s["id"], "metrics": m, "head": ledger.head()}, indent=1))
    print(service.verified_plan(s["id"]))


def seed_heads() -> dict:
    """Replay both demo specs exactly like app startup seeding; return each session's ledger head."""
    _fresh_db()
    heads = {}
    for spec in ("auth", "upload"):
        s = service.create_session(spec, "replay")
        scheduler.run_session(s["id"], delay=0)
        heads[spec] = {"session_id": s["id"], **ledger.head(s["id"])}
    return heads


def cmd_anchors() -> None:
    heads = seed_heads()
    service.ANCHORS.write_text(json.dumps(heads, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(heads, indent=1))


def _one(spec: str, pipeline: str, mode: str) -> dict:
    _fresh_db()
    s = service.create_session(spec, mode, pipeline=pipeline)
    t0 = time.perf_counter()
    m = baseline.run_baseline(s["id"]) if pipeline == "baseline" else scheduler.run_session(
        s["id"], fixtures=False, delay=0)
    m["seconds"] = round(time.perf_counter() - t0, 1)
    return m


def cmd_benchmark(spec: str, runs: int) -> None:
    mode = settings().llm_mode
    if mode == "replay":
        raise SystemExit("benchmark needs LLM_MODE=local or cloud (no synthetic numbers from replay)")
    if settings().record:
        raise SystemExit("set RECORD=0 for benchmark runs")
    provider, model = llm.provider_for(mode)
    result = {"spec": spec, "runs": runs, "mode": mode, "provider": provider, "model": model,
              "fixtures": False, "date": datetime.now(timezone.utc).date().isoformat(), "pipelines": {}}
    for pipeline in ("baseline", "grimoire"):
        samples = [_one(spec, pipeline, mode) for _ in range(runs)]
        result["pipelines"][pipeline] = {
            f: {"median": statistics.median(x[f] for x in samples), "min": min(x[f] for x in samples),
                "max": max(x[f] for x in samples)} for f in FIELDS}
        result["pipelines"][pipeline]["samples"] = samples
    data = json.loads(service.BENCHMARK.read_text(encoding="utf-8")) if service.BENCHMARK.exists() else {}
    data[spec] = result
    service.BENCHMARK.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result["pipelines"], indent=1, default=str))


def main() -> None:
    ap = argparse.ArgumentParser(prog="grimoire")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--spec", choices=["auth", "upload"], required=True)
    r.add_argument("--max-ksis", type=int)
    sub.add_parser("anchors")
    b = sub.add_parser("benchmark")
    b.add_argument("--spec", choices=["auth", "upload"], required=True)
    b.add_argument("--runs", type=int, default=3)
    a = ap.parse_args()
    if a.cmd == "run":
        cmd_run(a.spec, a.max_ksis)
    elif a.cmd == "anchors":
        cmd_anchors()
    else:
        cmd_benchmark(a.spec, a.runs)


if __name__ == "__main__":
    main()
