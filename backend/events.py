"""In-process event bus. Listeners run synchronously; WebSocket clients get events via their loop."""
import asyncio
import logging
import threading
from typing import Callable

log = logging.getLogger(__name__)
_listeners: list[Callable[[dict], None]] = []
_clients: set[asyncio.Queue] = set()
_loop: asyncio.AbstractEventLoop | None = None
_lock = threading.Lock()


def set_loop(loop: asyncio.AbstractEventLoop) -> None:
    global _loop
    _loop = loop


def subscribe(fn: Callable[[dict], None]) -> None:
    with _lock:
        _listeners.append(fn)


def unsubscribe(fn: Callable[[dict], None]) -> None:
    with _lock:
        if fn in _listeners:
            _listeners.remove(fn)


def add_client() -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=1000)
    _clients.add(q)
    return q


def remove_client(q: asyncio.Queue) -> None:
    _clients.discard(q)


def _put(q: asyncio.Queue, event: dict) -> None:
    if not q.full():
        q.put_nowait(event)


def emit(event: dict) -> None:
    """Deliver to listeners, then broadcast to WebSocket clients (thread-safe)."""
    with _lock:
        listeners = list(_listeners)
    for fn in listeners:
        fn(event)
    if _loop is None or _loop.is_closed():
        return
    for q in list(_clients):
        try:
            _loop.call_soon_threadsafe(_put, q, event)
        except RuntimeError:
            log.debug("event loop closed; dropping event")
