"""The ``arcgis_*`` tools, against a stand-in for the add-in in ArcGIS Pro.

The commands themselves need ArcGIS Pro. What can be held without it is: what they are asked, that the add-in asks
the user before every command that changes something, and how a refusal comes back.
"""

from __future__ import annotations

import ast
import importlib.util
import inspect
import json
import re
import socket
import sys
import threading
import tomllib
import types
from pathlib import Path

import pytest
import pytest_asyncio
from fastmcp import Client

from arcgis_link import bridge, tools

ROOT = Path(__file__).resolve().parent.parent
ADDIN = ROOT / "arcgis-addin"
TOKEN = "ab" * 32


@pytest.fixture
def arcgis(tmp_path, monkeypatch):
    """An open ArcGIS Pro that says yes to everything, unless told otherwise."""
    seen: list[dict] = []
    replies: dict[str, dict] = {}
    listener = socket.create_server(("127.0.0.1", 0))
    port = listener.getsockname()[1]

    def serve() -> None:
        while True:
            try:
                wire, _ = listener.accept()
            except OSError:
                return
            with wire:
                request = json.loads(wire.makefile("r", encoding="utf-8").readline())
                seen.append(request)
                command = request["command"]
                if command == "plan_import":
                    request["written"] = Path(request["args"]["file"]).read_bytes()[:15]
                if command == "picture":
                    Path(request["args"]["output"]).write_bytes(b"\x89PNG")
                answer = replies.get(command, {"ok": True, "result": {"did": command}})
                wire.sendall((json.dumps(answer) + "\n").encode())

    threading.Thread(target=serve, daemon=True).start()
    folder = tmp_path / "tokens"
    folder.mkdir()
    (folder / f"arcgis-{port}").write_text(TOKEN, encoding="ascii")
    monkeypatch.setenv("URBAN_CAD_ARCGIS_DIR", str(folder))
    monkeypatch.setenv("ARCGIS_LINK_PORT", str(port))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    yield type("Pro", (), {"seen": seen, "replies": replies})
    listener.close()


@pytest.fixture(scope="module")
def linked():
    """A second copy of server.py with these tools on; the suite's own copy stays without them."""
    import config

    was = config.settings.arcgis_tools
    config.settings.arcgis_tools = "on"
    try:
        spec = importlib.util.spec_from_file_location("server_with_arcgis", ROOT / "server.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        yield module
    finally:
        from discovery.aliases import PLUGIN_ALIASES

        PLUGIN_ALIASES.clear()
        sys.modules.pop("server_with_arcgis", None)
        config.settings.arcgis_tools = was


@pytest_asyncio.fixture
async def client(linked):
    async with Client(linked.mcp) as connected:
        await connected.call_tool("drawing_new", {})
        yield connected


async def _call(client, name, /, **args):
    result = await client.call_tool(name, args, raise_on_error=False)
    return result.is_error, result.structured_content


def _commands() -> dict[str, ast.FunctionDef]:
    tree = ast.parse((ADDIN / "Install" / "urban_cad.py").read_text(encoding="utf-8"))
    functions = {f.name: f for f in tree.body if isinstance(f, ast.FunctionDef)}
    table = next(
        n for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "COMMANDS"
    )
    names = [n.id for n in ast.walk(table.value.generators[0].iter) if isinstance(n, ast.Name)]
    return {name: functions[name] for name in names}


def test_every_command_a_tool_sends_exists_with_those_arguments() -> None:
    commands, sent = _commands(), set()
    for spec in tools.TOOLS:
        for call in ast.walk(ast.parse(inspect.getsource(spec.run))):
            if not (isinstance(call, ast.Call) and getattr(call.func, "id", "") == "_ask"):
                continue
            name = call.args[0].value
            takes = commands[name].args
            known = {a.arg for a in takes.args[1:]}
            given = {k.arg for k in call.keywords}
            needed = known - {a.arg for a in takes.args[len(takes.args) - len(takes.defaults) :]}
            assert given <= known, (spec.name, given - known)
            assert needed <= given, (spec.name, needed - given)
            sent.add(name)
    assert sent | {"status"} == set(commands)


def test_arcgis_pro_asks_before_every_command_that_changes_something() -> None:
    """A command missing from ``Reads`` asks; one that is in it must not touch the project or its data."""
    source = (ADDIN / "LinkModule.cs").read_text(encoding="utf-8")
    reads = set(re.findall(r'"(\w+)"', re.search(r"Reads = new\(\) \{(.*?)\}", source)[1]))
    assert reads <= set(_commands())
    assert set(_commands()) - reads == {
        "plan_import", "data_add", "style", "labels", "layer_set", "edit_apply", "edit_undo", "field_add",
        "analysis", "layout_create", "project_save",
    }  # fmt: skip


def test_the_add_in_has_the_project_s_version_and_takes_arcgis_pro_3_3() -> None:
    daml = (ADDIN / "Config.daml").read_text(encoding="utf-8")
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert f'version="{pyproject["project"]["version"]}" desktopVersion="3.3.0"' in daml
    assert "$EsriVersion = '3.3." in (ROOT / "scripts/plugin-build/arcgis.ps1").read_text(encoding="utf-8")  # fmt: skip


def test_the_tools_are_there_only_with_a_release_that_takes_the_add_in(monkeypatch) -> None:
    assert bridge.OLDEST == (3, 3)
    assert (3, 10) > bridge.OLDEST > (3, 2)


@pytest.mark.asyncio
async def test_the_plan_goes_over_as_a_file_and_the_file_is_cleaned_up(
    client, arcgis, tmp_path
) -> None:
    pytest.importorskip("pyproj")
    x, y = 565_000, 2_700_000
    await client.call_tool("drawing_settings", {"settings": {"units": "m"}})
    await client.call_tool("layer_create", {"name": "PLOTS"})
    points = [[x, y], [x + 25, y], [x + 25, y + 30], [x, y + 30]]
    drawn = await _call(client, "entity_create_polyline", points=points, closed=True, layer="PLOTS")
    assert not drawn[0], drawn
    failed, done = await _call(client, "arcgis_plan_import", epsg=32637, name="site", unit="m")
    assert not failed, done
    asked = arcgis.seen[-1]
    assert (asked["command"], asked["token"], asked["written"][:13]) == (
        "plan_import",
        TOKEN,
        b"SQLite format",
    )
    assert asked["args"]["title"] == "site" and asked["args"]["renew"] is False
    assert done["middle"]["latitude"] == pytest.approx(24.41, abs=0.01)
    assert not list((tmp_path / ".urban-cad-mcp" / "work").iterdir())


@pytest.mark.asyncio
async def test_an_edit_is_shown_first_and_then_made(client, arcgis) -> None:
    edit = {"layer": "Plots", "values": {"landuse": None}, "where": "OBJECTID = 1"}
    failed, shown = await _call(client, "arcgis_edit", **edit)
    assert not failed and shown["changed"] is False
    await _call(client, "arcgis_edit", **edit, expected_rows=1)
    assert [r["command"] for r in arcgis.seen] == ["edit_preview", "edit_apply"]
    assert arcgis.seen[-1]["args"]["values"] == {"landuse": None}
    assert (await _call(client, "arcgis_edit", layer="Plots", values={"a": 1}))[0]


@pytest.mark.asyncio
async def test_a_picture_comes_back(client, arcgis) -> None:
    result = await client.call_tool("arcgis_look", {})
    assert [part.type for part in result.content] == ["image", "text"]


@pytest.mark.asyncio
async def test_a_refusal_says_what_arcgis_pro_said(client, arcgis) -> None:
    arcgis.replies["style"] = {"ok": False, "kind": "args", "error": "no layer named 'X'"}
    arcgis.replies["project_save"] = {"ok": False, "kind": "refused", "error": "The user said No"}
    failed, wrong = await _call(client, "arcgis_style", layer="X", colour="#112233")
    assert failed and wrong["kind"] == "invalid_args" and "no layer named 'X'" in wrong["message"]
    failed, no = await _call(client, "arcgis_save")
    assert failed and no["kind"] == "arcgis_failed" and "The user said No" in no["message"]


@pytest.mark.asyncio
async def test_without_arcgis_pro_the_way_there_is_named(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("URBAN_CAD_ARCGIS_DIR", str(tmp_path))
    monkeypatch.delenv("ARCGIS_LINK_PORT", raising=False)
    failed, answer = await _call(client, "arcgis_status")
    assert failed and answer["capability"] == "arcgis_pro" and "3.3 or later" in answer["message"]


@pytest.mark.asyncio
async def test_a_batch_must_say_what_a_failure_leaves_behind(client, arcgis) -> None:
    steps = [{"tool": "arcgis_labels", "args": {"layer": "Plots", "show": False}}]
    failed, answer = await _call(client, "cad_batch", steps=steps)
    assert "ArcGIS Pro project" in json.dumps(answer)
    failed, answer = await _call(client, "cad_batch", steps=steps, on_error="stop")
    assert not failed and answer["succeeded"] == 1


def test_the_sheet_s_legend_leaves_out_a_class_with_nothing_on_the_map(monkeypatch) -> None:
    """A layer coloured by land use keeps a grey "No value" for later values; the legend listed it empty."""
    monkeypatch.setitem(sys.modules, "arcpy", types.ModuleType("arcpy"))
    path = ADDIN / "Install" / "urban_cad.py"
    spec = importlib.util.spec_from_file_location("urban_cad_under_test", path)
    addin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(addin)
    items = [types.SimpleNamespace(showVisibleFeatures=False) for _ in range(2)]
    made = []

    def surround(box, kind, frame, name):
        made.append(kind)
        return types.SimpleNamespace(items=items)

    addin._legend(types.SimpleNamespace(createMapSurroundElement=surround), "box", "frame")

    assert made == ["LEGEND"]
    assert all(item.showVisibleFeatures for item in items)


@pytest.mark.asyncio
async def test_a_look_inside_a_batch_shows_its_picture(client, arcgis) -> None:
    result = await client.call_tool(
        "cad_batch", {"steps": [{"tool": "arcgis_look", "args": {}}]}, raise_on_error=False
    )

    assert [part.type for part in result.content] == ["text", "image"]
    [row] = result.structured_content["results"]
    assert row["status"] == "ok"
    assert row["result"]["pictures"] == 1
    assert "did" in row["result"]["text"]

