"""The panel in Civil 3D: what the server tells it, and that telling never disturbs a tool."""

from __future__ import annotations

import json
import socket
import threading

import pytest
from fastmcp import Client

import server
from civil3d import activity, bridge


class Panel:
    """A plugin that only takes notices."""

    def __init__(self, answer: dict | None = None) -> None:
        self.answer, self.seen, self.connections = answer or {"ok": True}, [], 0
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]
        self.open: list[socket.socket] = []
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self) -> None:
        while True:
            try:
                conn, _ = self.listener.accept()
            except OSError:
                return
            self.connections += 1
            self.open.append(conn)
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn: socket.socket) -> None:
        try:
            for line in conn.makefile("r", encoding="utf-8"):
                self.seen.append(json.loads(line))
                conn.sendall((json.dumps(self.answer) + "\n").encode())
        except OSError:
            pass

    def drop(self) -> None:
        for conn in self.open:
            conn.shutdown(socket.SHUT_RDWR)
        self.open.clear()


@pytest.fixture
def notifier(monkeypatch):
    fresh = activity.Notifier()
    fresh.enabled = True
    monkeypatch.setattr(activity, "NOTIFIER", fresh)
    return fresh


def test_notices_arrive_in_order_over_one_connection(monkeypatch, notifier) -> None:
    panel = Panel()
    monkeypatch.setattr(bridge, "PORT", panel.port)
    step = activity.Step("layer_create", step=2, steps=5)
    step.end("failed", "No such\n layer")
    notifier._queue.join()
    first, last = (request["args"] for request in panel.seen)
    assert panel.connections == 1
    assert {request["tool"] for request in panel.seen} == {"system.activity"}
    assert (first["state"], first["tool"], first["step"], first["steps"]) == (
        "running",
        "layer_create",
        2,
        5,
    )
    assert (last["id"], last["state"], last["error"]) == (first["id"], "failed", "No such layer")
    panel.drop()  # Civil 3D was closed and opened again
    activity.Step("layer_list")
    notifier._queue.join()
    assert panel.seen[-1]["args"]["tool"] == "layer_list" and panel.connections == 2


def test_an_older_plugin_is_left_alone(monkeypatch, notifier) -> None:
    panel = Panel({"ok": False, "error": "Unknown tool 'system.activity'."})
    monkeypatch.setattr(bridge, "PORT", panel.port)
    for _ in range(5):
        activity.Step("layer_list").end("done")
    notifier._queue.join()
    assert len(panel.seen) == 1


def test_no_civil_3d_costs_a_tool_nothing(monkeypatch, notifier) -> None:
    monkeypatch.setattr(bridge, "PORT", 9)
    activity.Step("layer_list").end("done")
    notifier._queue.join()
    assert notifier._quiet_until > 0


@pytest.mark.parametrize(
    ("tool", "backend", "expected"),
    [
        ("c3d_surface_create", "ezdxf", True),
        ("entity_add_line", "com", True),
        ("entity_add_line", "ezdxf", False),
        ("blender_render", "com", False),
        ("search_tools", "com", False),
    ],
)
def test_only_work_in_the_open_program_is_shown(tool, backend, expected) -> None:
    assert activity.shows(tool, backend, {"c3d_surface_create"}) is expected


@pytest.mark.asyncio
async def test_a_batch_shows_each_step_and_what_was_undone(monkeypatch, notifier) -> None:
    sent = []
    monkeypatch.setattr(notifier, "send", lambda notice, client: sent.append(notice))
    monkeypatch.setattr(activity, "shows", lambda *_: True)
    steps = [
        {"tool": "layer_create", "args": {"name": "ROAD"}},
        {"tool": "layer_delete", "args": {"name": "NOT THERE"}},
    ]
    async with Client(server.mcp) as client:
        await client.call_tool("drawing_new", {})
        sent.clear()
        await client.call_tool(
            "cad_batch", {"steps": steps, "on_error": "rollback"}, raise_on_error=False
        )
    ends = {(n["tool"], n["step"]): n for n in sent if n["state"] != "running"}
    assert ends["layer_create", 1]["state"] == "done"
    assert ends["layer_delete", 2]["state"] == "failed" and ends["layer_delete", 2]["error"]
    assert ends["cad_batch", 0]["error"] == "1 of 2 steps failed; every step was undone"
    assert len(sent) == 6
