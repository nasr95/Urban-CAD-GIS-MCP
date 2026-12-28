"""The question Civil 3D asks before the first change names the assistant that made the call."""

from __future__ import annotations

import anyio
import pytest
from fastmcp import Client, FastMCP
from mcp.types import Implementation

from civil3d import bridge


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("info", "expected"),
    [
        (Implementation(name="claude-code", version="1"), "Claude Code"),
        (Implementation(name="claude-ai", version="1"), "Claude"),
        (Implementation(name="codex-mcp-client", version="1"), "Codex"),
        (Implementation(name="cursor-vscode", title="Cursor", version="1"), "Cursor"),
        (Implementation(name="something-new", version="1"), "something-new"),
    ],
)
async def test_the_request_carries_the_assistants_name(monkeypatch, info, expected) -> None:
    sent = []

    def _send(req, timeout, port=None):
        sent.append(req)
        return {"ok": True, "result": {}}

    monkeypatch.setattr(bridge, "_send", _send)
    monkeypatch.setattr(bridge, "PORT", 1)
    server = FastMCP("test")

    @server.tool
    async def draw() -> str:
        # A worker thread, as civil3d.engine does it.
        await anyio.to_thread.run_sync(bridge.call, "drafting.line", {})
        return "done"

    async with Client(server, client_info=info) as client:
        await client.call_tool("draw")
    assert [req["client"] for req in sent] == [expected]


def test_no_name_outside_a_call() -> None:
    assert bridge.client_name() == ""
