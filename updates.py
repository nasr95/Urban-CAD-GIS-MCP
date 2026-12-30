"""New releases: a look at GitHub once a day, the news for the user, and the setup file run after a yes.

The look asks the public list of releases and sends nothing about the user or the computer; ``UPDATE_CHECK=off`` stops
it. What a release says is kept in ``~/.urban-cad-mcp/update.json`` and reaches the user through the assistant, once a
day. Nothing is installed until the user agrees: ``system_update(install=True)`` then runs the release's own setup file.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
from pathlib import Path

from version import __version__

__all__ = ["check", "install", "latest", "notice", "parse", "start", "status"]

log = logging.getLogger("autocad_mcp.updates")

REPO = "https://github.com/nasr95/Urban-CAD-GIS-MCP"
RELEASES = "https://api.github.com/repos/nasr95/Urban-CAD-GIS-MCP/releases?per_page=10"
SETUP = "Urban-Cad-Setup.cmd"
DAY = 24 * 3600
MAX_POINTS, MAX_POINT = 6, 220
#: The line above the points in the release notes, in Arabic and in English.
HEADINGS = {"ar": "الجديد في هذا الإصدار", "en": "New in this release"}
#: The setup file's exit codes.
OUTCOMES = {0: "installed", 1: "incomplete", 2: "close_first"}

#: False where the user is not at this computer (the HTTP transport).
here = True
_lock = threading.Lock()
_run: dict | None = None


def _root() -> Path:
    return Path(os.environ.get("URBAN_CAD_HOME") or Path.home() / ".urban-cad-mcp")


def _enabled() -> bool:
    return here and os.environ.get("UPDATE_CHECK", "").strip().lower() not in (
        "off",
        "0",
        "false",
        "no",
    )


def _numbers(version: str) -> tuple[int, ...] | None:
    found = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(version).strip())
    return tuple(int(part) for part in found.groups()) if found else None


def _get(url: str, limit: int) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "urban-cad-gis-mcp"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        data = answer.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{url} is larger than {limit} bytes")
    return data


def _points(notes: str, heading: str) -> list[str]:
    """The points under ``heading``, as plain text of a limited length."""
    points: list[str] = []
    inside = False
    for line in notes.splitlines():
        text = line.strip()
        if not inside:
            inside = text.strip("*#: ") == heading
        elif text.startswith("- "):
            plain = re.sub(r"\[([^\]]*)\]\([^)]*\)|https?://\S+|<[^>]*>|[*`]", r"\1", text[2:])
            plain = " ".join("".join(c if c.isprintable() else " " for c in plain).split())
            points.append(plain if len(plain) <= MAX_POINT else plain[: MAX_POINT - 1] + "…")
        elif text:
            break
    return points[:MAX_POINTS]


def parse(releases: list[dict]) -> dict | None:
    """The newest release that carries the setup file, or None. Every alpha is a pre-release, so those count."""
    best: dict | None = None
    for release in releases:
        numbers = _numbers(release.get("tag_name") or "")
        asset = next((a for a in release.get("assets") or [] if a.get("name") == SETUP), None)
        if release.get("draft") or numbers is None or asset is None:
            continue
        if best is None or numbers > _numbers(best["version"]):
            notes = release.get("body") or ""
            version = ".".join(map(str, numbers))
            best = {
                "version": version,
                "url": f"{REPO}/releases/tag/v{version}",
                "news": {lang: _points(notes, heading) for lang, heading in HEADINGS.items()},
                "sha256": str(asset.get("digest") or "").removeprefix("sha256:").lower(),
            }
    return best


def _read() -> dict:
    try:
        kept = json.loads((_root() / "update.json").read_text(encoding="utf-8"))
        return kept if isinstance(kept, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(**changes) -> None:
    path = _root() / "update.json"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(f"update.{uuid.uuid4().hex}.tmp")
        part.write_text(json.dumps({**_read(), **changes}, ensure_ascii=False), encoding="utf-8")
        part.replace(path)
    except OSError as exc:
        log.debug("update.json was not written: %s", exc)


def check() -> None:
    """Ask GitHub now and keep the answer. Raises when it cannot be reached."""
    release = parse(json.loads(_get(RELEASES, 4_000_000)))
    _write(checked=time.time(), release=release)


def start() -> None:
    """Look in the background, at most once a day. A failure is only logged: the next start tries again."""
    if not _enabled() or 0 <= time.time() - _read().get("checked", 0) < DAY:
        return

    def look() -> None:
        try:
            check()
        except Exception as exc:  # no network is an ordinary day
            log.info("No look for a new release: %s", exc)

    threading.Thread(target=look, name="update-check", daemon=True).start()


def latest() -> dict | None:
    """The kept release when it is newer than this one."""
    release = _read().get("release")
    try:
        newer = _numbers(release["version"]) > _numbers(__version__)
    except (TypeError, KeyError):
        return None
    return release if newer else None


def notice() -> dict | None:
    """What the assistant should tell the user now, or None. Each release is told once a day."""
    if not _enabled():
        return None
    release = latest()
    if release is None:
        return None
    told = _read().get("told") or {}
    if told.get("version") == release["version"] and 0 <= time.time() - told.get("at", 0) < DAY:
        return None
    _write(told={"version": release["version"], "at": time.time()})
    return {
        "version": release["version"],
        "installed": __version__,
        "news": release["news"],
        "tell_the_user": (
            "After answering, tell the user in their own language, in short points: "
            f"«نصرالله حدّث الأداة إلى {release['version']}» and what is in news. Then ask whether to update now. "
            "Only after their yes: system_update(install=true)."
        ),
    }


def _ours() -> bool:
    """True when the setup file installed the server that is running."""
    return sys.platform == "win32" and Path(sys.prefix).resolve().is_relative_to(_root().resolve())


def _outcome() -> dict:
    """How far the setup file is. Its own text is in Arabic."""
    ended = _run["process"].poll() is not None  # before the file, which is written before the end
    code = _run["folder"] / "result.code"
    if not code.exists():
        if not ended:
            return {
                "state": "running",
                "version": _run["version"],
                "next": "Call system_update again in a minute.",
            }
        return {"state": "incomplete", "version": _run["version"], "next": "Try again."}
    state = OUTCOMES.get(int(code.read_text().strip() or 1), "incomplete")
    text = (_run["folder"] / "result.txt").read_text(encoding="utf-8", errors="replace").strip()
    return {
        "state": state,
        "version": _run["version"],
        "text": text,
        "next": {
            "installed": "Ask the user to close this assistant completely and open it again.",
            "close_first": "Nothing was changed. Ask the user to save their work and close the programs in text, "
            "then call again with install=true. Never close them yourself.",
            "incomplete": "Tell the user which step in text did not finish, then try again.",
        }[state],
    }


def install(wait: float = 20.0) -> dict:
    """Run the newest release's setup file and answer after ``wait`` seconds at most; ``status`` has the rest."""
    global _run
    with _lock:
        if _run is None or _outcome()["state"] not in ("running", "installed"):
            check()
            release = latest()
            if release is None:
                return {"state": "up_to_date", "version": __version__}
            if not _ours():
                return {
                    "state": "manual",
                    "version": release["version"],
                    "next": f"The setup file did not install this server. Update it the way it was installed: {REPO}",
                }
            _run = _start(release)
        limit = time.monotonic() + wait
        while (now := _outcome())["state"] == "running" and time.monotonic() < limit:
            time.sleep(0.25)
        return now


def _start(release: dict) -> dict:
    version = release["version"]
    data = _get(f"{REPO}/releases/download/v{version}/{SETUP}", 2_000_000)
    if hashlib.sha256(data).hexdigest() != release["sha256"]:
        raise ValueError(
            "The setup file is not the one GitHub lists, so it was not run. Try again later."
        )
    folder = _root() / "run" / uuid.uuid4().hex
    folder.mkdir(parents=True)
    (folder / SETUP).write_bytes(data)
    lines = (
        "@echo off",
        f'call "%~dp0{SETUP}" /quiet > "%~dp0result.txt" 2>&1',
        '>"%~dp0result.part" echo %errorlevel%',
        'move /y "%~dp0result.part" "%~dp0result.code" >nul',
    )
    (folder / "run.cmd").write_bytes(("\r\n".join(lines) + "\r\n").encode("ascii"))
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    # The folder is the working directory, so a user name in Arabic never reaches cmd's command line.
    process = subprocess.Popen(
        ["cmd.exe", "/d", "/c", r".\run.cmd"],
        cwd=folder,
        creationflags=flags,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    log.info("Setup of %s started in %s", version, folder)
    return {"version": version, "folder": folder, "process": process}


def status() -> dict:
    """An update in progress, else what the newest release brings."""
    if _run is not None:
        return _outcome()
    check()
    release = latest()
    if release is None:
        return {"state": "up_to_date", "version": __version__}
    _write(told={"version": release["version"], "at": time.time()})
    return {
        "state": "available",
        "version": release["version"],
        "installed": __version__,
        "news": release["news"],
        "url": release["url"],
    }
