"""New releases: the once-a-day look, the news the assistant passes on, and the setup file (updates.py)."""

import hashlib
import json
import sys
import time

import pytest
from fastmcp import Client

import server
import updates

NOTES = """<div dir="rtl">

الحمد لله، هذا إصدار ألفا 9.1.0.

**الجديد في هذا الإصدار**
- **لوحة:** تعرض `الخطوة` الحالية، [التفاصيل](https://example.com/x).
- <b>تحديث</b> أسرع

**للتركيب:** أغلق البرنامج
- ليست من الجديد

</div>

**New in this release**
- **Panel:** shows the step.
"""


def _release(tag, notes=NOTES, setup=b"@exit /b 0\r\n", **more):
    digest = "sha256:" + hashlib.sha256(setup).hexdigest()
    asset = {"name": updates.SETUP, "digest": digest}
    return {
        "tag_name": tag,
        "draft": False,
        "prerelease": True,
        "body": notes,
        "assets": [asset],
        **more,
    }


@pytest.fixture
def github(monkeypatch, tmp_path):
    """A list of releases in place of GitHub's, a folder of its own, and the look turned on."""
    state = {"releases": [_release("v9.1.0")], "setup": b"@exit /b 0\r\n", "asked": []}

    def get(url, limit):
        state["asked"].append(url)
        return json.dumps(state["releases"]).encode() if url == updates.RELEASES else state["setup"]

    monkeypatch.setenv("URBAN_CAD_HOME", str(tmp_path / "نصر الله"))
    monkeypatch.setenv("UPDATE_CHECK", "on")
    monkeypatch.setattr(updates, "_get", get)
    monkeypatch.setattr(updates, "_run", None)
    monkeypatch.setattr(updates, "here", True)
    return state


def test_the_newest_release_with_a_setup_file_wins():
    found = updates.parse(
        [
            _release("v9.1.0"),
            _release("v9.10.0"),
            _release("v9.11.0", assets=[]),
            _release("v9.12.0", draft=True),
            _release("nightly"),
        ]
    )
    assert found["version"] == "9.10.0"
    assert found["url"] == f"{updates.REPO}/releases/tag/v9.10.0"


def test_the_points_are_plain_short_text():
    news = updates.parse([_release("v9.1.0")])["news"]
    assert news == {
        "ar": ["لوحة: تعرض الخطوة الحالية، التفاصيل.", "تحديث أسرع"],
        "en": ["Panel: shows the step."],
    }
    long = "**New in this release**\n" + "\n".join("- " + "x" * 500 for _ in range(20))
    points = updates.parse([_release("v9.1.0", long)])["news"]["en"]
    assert len(points) == updates.MAX_POINTS and {len(p) for p in points} == {updates.MAX_POINT}


def test_the_news_is_told_once_a_day(github, monkeypatch):
    assert updates.notice() is None  # nothing was looked up yet
    updates.check()
    news = updates.notice()
    assert news["version"] == "9.1.0" and "نصرالله حدّث الأداة إلى 9.1.0" in news["tell_the_user"]
    assert updates.notice() is None
    now = time.time()
    monkeypatch.setattr(updates.time, "time", lambda: now + updates.DAY + 60)
    assert updates.notice() is not None


@pytest.mark.parametrize("tag", ["v0.0.1", f"v{updates.__version__}"])
def test_an_older_or_the_same_release_is_no_news(github, tag):
    github["releases"] = [_release(tag)]
    updates.check()
    assert updates.notice() is None
    assert updates.status()["state"] == "up_to_date"


def test_the_look_is_once_a_day_and_can_be_turned_off(github, monkeypatch):
    def look():
        updates.start()
        for thread in updates.threading.enumerate():
            if thread.name == "update-check":
                thread.join(10)
        return len(github["asked"])

    monkeypatch.setenv("UPDATE_CHECK", "off")
    assert look() == 0
    monkeypatch.setenv("UPDATE_CHECK", "on")
    assert look() == look() == 1


def test_a_damaged_file_and_no_network_are_quiet(github, monkeypatch):
    updates._root().mkdir(parents=True)
    (updates._root() / "update.json").write_text('{"release": {"version": 5}', encoding="utf-8")
    assert updates.notice() is None

    def down(url, limit):
        raise OSError("no network")

    monkeypatch.setattr(updates, "_get", down)
    updates.start()


@pytest.mark.asyncio
async def test_the_news_reaches_the_assistant_beside_an_answer_once(github):
    updates.check()
    async with Client(server.mcp) as client:
        failed = await client.call_tool("entity_get", {"handle": "FFFF"}, raise_on_error=False)
        first = await client.call_tool("system_status", {})
        second = await client.call_tool("system_status", {})
    assert failed.is_error and "update_available" not in str(failed.structured_content)
    assert first.structured_content["update_available"]["version"] == "9.1.0"
    assert "update_available" in first.content[-1].text
    assert "update_available" not in second.structured_content and len(second.content) == 1


@pytest.mark.asyncio
async def test_a_batch_carries_it_outside_its_steps(github):
    updates.check()
    async with Client(server.mcp) as client:
        steps = [{"tool": "system_about", "args": {}}]
        done = await client.call_tool("cad_batch", {"steps": steps})
    assert done.structured_content["update_available"]["version"] == "9.1.0"


@pytest.mark.asyncio
async def test_the_tool_tells_what_is_new_and_installs_nothing_unasked(github):
    async with Client(server.mcp) as client:
        out = (await client.call_tool("system_update", {})).structured_content
    assert (out["state"], out["version"]) == ("available", "9.1.0")
    assert set(github["asked"]) == {updates.RELEASES}


def test_a_server_from_elsewhere_is_not_updated_by_the_setup_file(github):
    assert updates.install()["state"] == "manual"
    assert github["asked"] == [updates.RELEASES]


def test_a_file_that_is_not_the_listed_one_never_runs(github, monkeypatch):
    monkeypatch.setattr(updates, "_ours", lambda: True)
    monkeypatch.setattr(updates.subprocess, "Popen", lambda *a, **k: pytest.fail("it ran"))
    github["setup"] = b"@echo changed\r\n"
    with pytest.raises(ValueError, match="not the one GitHub lists"):
        updates.install()


@pytest.mark.skipif(sys.platform != "win32", reason="the setup file is a Windows one")
@pytest.mark.parametrize(
    ("code", "state"), [(0, "installed"), (1, "incomplete"), (2, "close_first")]
)
def test_the_setup_file_runs_and_its_exit_code_is_read(github, monkeypatch, code, state):
    setup = f"@echo %~1 AutoCAD\r\n@exit /b {code}\r\n".encode()
    github.update(setup=setup, releases=[_release("v9.1.0", setup=setup)])
    monkeypatch.setattr(updates, "_ours", lambda: True)
    out = updates.install()
    assert (out["state"], out["text"]) == (state, "/quiet AutoCAD")
    assert updates.status() == out
    downloads = [url for url in github["asked"] if url != updates.RELEASES]
    assert downloads == [f"{updates.REPO}/releases/download/v9.1.0/{updates.SETUP}"]
    updates.install()  # again: only when it did not finish
    assert len([url for url in github["asked"] if url != updates.RELEASES]) == (
        1 if code == 0 else 2
    )


@pytest.mark.skipif(sys.platform != "win32", reason="the setup file is a Windows one")
def test_a_long_setup_answers_before_it_ends(github, monkeypatch):
    setup = b"@ping -n 3 127.0.0.1 >nul\r\n@exit /b 0\r\n"
    github.update(setup=setup, releases=[_release("v9.1.0", setup=setup)])
    monkeypatch.setattr(updates, "_ours", lambda: True)
    assert updates.install(wait=0)["state"] == "running"
    assert updates.install(wait=15)["state"] == "installed"
