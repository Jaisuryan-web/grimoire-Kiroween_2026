"""FastAPI app: REST, WebSocket, static UI, startup seeding."""
import asyncio
import json
import logging
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from backend import blackboard, clock, db, events, ledger, live, metrics, scheduler, service
from backend.config import ROOT, settings
from backend.models import RunBody, SessionCreate, TamperBody

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("grimoire")
STATIC = ROOT / "backend" / "static"


def seed() -> None:
    """Fresh DB with the two demo sessions in replay mode on the fixed clock."""
    db.init_schema(fresh=True)
    clock.reset()
    for spec in ("auth", "upload"):
        s = service.create_session(spec, "replay")
        scheduler.run_session(s["id"], delay=0)
    log.info("seeded demo sessions; ledger head %s", ledger.head())


@asynccontextmanager
async def lifespan(_: FastAPI):
    events.set_loop(asyncio.get_running_loop())
    if settings().demo_seed:
        await asyncio.to_thread(seed)
    else:
        db.init_schema()
    yield


app = FastAPI(title="GRIMOIRE", lifespan=lifespan)


def _ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")


def _session(session_id: str) -> dict:
    s = blackboard.get_session(session_id)
    if not s:
        raise HTTPException(404, "session not found")
    return s


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/sessions")
def sessions() -> list[dict]:
    return blackboard.list_sessions()


@app.post("/sessions", status_code=201)
def create_session(body: SessionCreate, request: Request) -> dict:
    ip = _ip(request)
    if not live.post_allowed(ip):
        raise HTTPException(429, "too many requests; try again in a minute")
    if body.mode == "live":
        ok, reason = live.try_consume(ip)
        if not ok:
            raise HTTPException(429, reason)
    return service.create_session(body.spec, body.mode)


@app.post("/sessions/{session_id}/run", status_code=202)
def run_session(session_id: str, body: RunBody, tasks: BackgroundTasks) -> dict:
    s = _session(session_id)
    if s["status"] != "created":
        raise HTTPException(409, f"session is {s['status']}")
    max_ksis = min(body.max_ksis, settings().live_max_ksis) if s["mode"] == "live" else body.max_ksis
    tasks.add_task(_run_safe, session_id, max_ksis)
    return {"session_id": session_id, "max_ksis": max_ksis, "status": "started"}


def _run_safe(session_id: str, max_ksis: int) -> None:
    try:
        scheduler.run_session(session_id, max_ksis)
    except Exception:  # noqa: BLE001 - background task; status set to failed by scheduler
        log.exception("run failed for %s", session_id)


@app.get("/sessions/{session_id}/entries")
def entries(session_id: str, level: int | None = None, status: str | None = None) -> list[dict]:
    _session(session_id)
    return blackboard.get_entries(session_id, level=level, status=status)


@app.get("/sessions/{session_id}/agenda")
def agenda(session_id: str) -> list[dict]:
    _session(session_id)
    return scheduler.agenda(session_id)


@app.get("/sessions/{session_id}/metrics")
def session_metrics(session_id: str) -> dict:
    _session(session_id)
    return metrics.compute(session_id)


@app.get("/sessions/{session_id}/plan")
def plan(session_id: str) -> dict:
    _session(session_id)
    return {"markdown": service.verified_plan(session_id)}


@app.get("/ledger")
def ledger_blocks(session_id: str | None = None) -> list[dict]:
    return ledger.blocks(session_id)


@app.get("/ledger/verify")
def ledger_verify(anchor_seq: int | None = None, anchor_hash: str | None = None) -> dict:
    return service.verify(anchor_seq, anchor_hash)


@app.get("/anchors")
def anchors() -> dict:
    return service.anchors()


@app.get("/benchmark")
def benchmark() -> dict:
    if not service.BENCHMARK.exists():
        return {"available": False}
    return {"available": True, **json.loads(service.BENCHMARK.read_text(encoding="utf-8"))}


@app.get("/live/status")
def live_status() -> dict:
    return live.status()


@app.post("/demo/tamper")
def demo_tamper(body: TamperBody) -> dict:
    try:
        return service.tamper(body.seq, body.forge)
    except ValueError as err:
        raise HTTPException(400, str(err)) from err


@app.websocket("/ws")
async def ws(socket: WebSocket) -> None:
    await socket.accept()
    q = events.add_client()
    try:
        while True:
            await socket.send_json(await q.get())
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        events.remove_client(q)


if STATIC.exists():
    app.mount("/", StaticFiles(directory=STATIC, html=True), name="ui")
