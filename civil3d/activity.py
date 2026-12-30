"""Tells the panel inside Civil 3D what the assistant is doing: every tool call and every step of a batch.

The server sends these notices, not the plugin, because most AutoCAD tools reach the program over COM and never pass
through the plugin. They leave on a thread of their own over one open connection and are dropped when no plugin
listens: a notice never delays or fails a tool call.
"""

from __future__ import annotations

import itertools
import json
import logging
import queue
import socket
import threading
import time
import uuid

from . import bridge

log = logging.getLogger(__name__)

#: How long to leave a plugin alone that did not answer, or that is older than the panel.
RETRY_S, OLD_PLUGIN_S = 15.0, 600.0

_ids = itertools.count(1)


class Notifier:
    """Sends the notices in order. ``enabled`` is off until the server has registered the plugin's tools."""

    def __init__(self) -> None:
        self.enabled = False
        self._queue: queue.Queue[dict] = queue.Queue(maxsize=1000)
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._socket: socket.socket | None = None
        self._port: int | None = None
        self._quiet_until = 0.0

    def send(self, notice: dict, client: str) -> None:
        if not self.enabled:
            return
        with self._lock:
            if self._thread is None:
                self._thread = threading.Thread(target=self._work, name="activity", daemon=True)
                self._thread.start()
        try:
            self._queue.put_nowait({"args": notice, "client": client})
        except queue.Full:
            log.debug("activity: the queue is full, a notice was dropped")

    def _work(self) -> None:
        while True:
            message = self._queue.get()
            try:
                if time.monotonic() >= self._quiet_until:
                    self._deliver(message)
            except (
                Exception
            ) as exc:  # the panel is a convenience: nothing here may matter to a tool
                log.debug("activity: %s", exc)
                self._close()
                self._quiet_until = time.monotonic() + RETRY_S
            finally:
                self._queue.task_done()

    def _deliver(self, message: dict) -> None:
        port = _target_port()
        if port is None:
            return
        if port != self._port:
            self._close()
        kept = self._socket is not None
        try:
            reply = self._exchange(message, port)
        except (OSError, ValueError):
            self._close()
            if not kept:
                raise
            reply = self._exchange(message, port)  # Civil 3D was restarted: connect again, once
        if not reply.get("ok"):
            self._close()
            self._quiet_until = time.monotonic() + OLD_PLUGIN_S

    def _exchange(self, message: dict, port: int) -> dict:
        if self._socket is None:
            self._socket = socket.create_connection((bridge.HOST, port), timeout=3)
            self._port = port
        request = {
            "id": next(_ids),
            "token": bridge.read_token(port),
            "tool": "system.activity",
            **message,
        }
        self._socket.sendall((json.dumps(request) + "\n").encode("utf-8"))
        answer = b""
        while not answer.endswith(b"\n"):
            chunk = self._socket.recv(4096)
            if not chunk:
                raise ConnectionResetError("the plugin closed the connection")
            answer += chunk
        return json.loads(answer)

    def _close(self) -> None:
        if self._socket is not None:
            self._socket.close()
        self._socket = self._port = None


def _target_port() -> int | None:
    """The Civil 3D the server talks to, or the only one there is. Never chooses between several."""
    if bridge.PORT or bridge._chosen:
        return bridge.current_port()
    ports = range(bridge.BASE_PORT, bridge.BASE_PORT + bridge.PORT_COUNT)
    found = [port for port in ports if bridge.token_file(port).exists()]
    return found[0] if len(found) == 1 else None


NOTIFIER = Notifier()


class Step:
    """One line of the panel: running from the moment it is made until ``end``."""

    def __init__(self, tool: str, *, step: int = 0, steps: int = 0) -> None:
        self._notice = {"id": uuid.uuid4().hex, "tool": tool, "step": step, "steps": steps}
        self._client = bridge.client_name() if NOTIFIER.enabled else ""
        self._send("running")

    def end(self, state: str, error: str | None = None) -> None:
        self._send(state, **({"error": " ".join(str(error).split())[:200]} if error else {}))

    def _send(self, state: str, **more) -> None:
        NOTIFIER.send({**self._notice, "state": state, **more}, self._client)


def shows(tool: str, backend: str | None, plugin_tools: set[str] | frozenset[str]) -> bool:
    """Whether a call belongs in the panel: it works in the open program, not on a file or in Blender."""
    if tool in plugin_tools:
        return True
    return backend == "com" and not tool.startswith("blender_") and tool not in _TALK


#: Tools that only speak with the assistant.
_TALK = frozenset({"search_tools", "describe_tool", "call_tool"})
