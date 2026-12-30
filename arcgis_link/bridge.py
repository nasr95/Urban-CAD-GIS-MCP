"""Sends one request to the add-in in ArcGIS Pro and waits for the answer. One JSON object per line."""

from __future__ import annotations

import itertools
import json
import os
import re
import socket
import sys
from pathlib import Path

from backends.capability import UnsupportedCapabilityError
from civil3d.bridge import client_name
from engineering.errors import InvalidArgsError

__all__ = ["ArcGISError", "call", "installed", "instances", "not_here"]

HOST, BASE_PORT, PORT_COUNT = "127.0.0.1", 8785, 10
#: The oldest ArcGIS Pro the add-in is made for.
OLDEST = (3, 3)
_ids = itertools.count(1)


class ArcGISError(RuntimeError):
    """ArcGIS Pro refused a request or broke on it."""

    kind = "arcgis_failed"

    def __init__(self, message: str):
        super().__init__(message)
        self.details: dict = {}


def _folder() -> Path:
    base = os.environ.get("URBAN_CAD_ARCGIS_DIR")
    return Path(base) if base else Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "UrbanCad"


def installed() -> tuple[int, int] | None:
    """The release of ArcGIS Pro on this computer, or None."""
    if sys.platform != "win32":
        return None
    import winreg

    for root in (
        winreg.HKEY_LOCAL_MACHINE,
        winreg.HKEY_CURRENT_USER,
    ):  # for everyone, or this user only
        try:
            with winreg.OpenKey(root, r"SOFTWARE\ESRI\ArcGISPro", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:  # fmt: skip
                found = re.match(r"(\d+)\.(\d+)", str(winreg.QueryValueEx(key, "Version")[0]))
        except OSError:
            continue
        if found:
            return int(found[1]), int(found[2])
    return None


def _candidates() -> list[int]:
    raw = os.environ.get("ARCGIS_LINK_PORT", "").strip()
    if raw.isdigit():
        return [int(raw)]
    ports = range(BASE_PORT, BASE_PORT + PORT_COUNT)
    return [port for port in ports if (_folder() / f"arcgis-{port}").exists()]


def _send(port: int, command: str, args: dict, timeout: float) -> dict:
    token = (_folder() / f"arcgis-{port}").read_text(encoding="ascii").strip()
    request = {"id": next(_ids), "token": token, "command": command, "args": args, "client": client_name()}  # fmt: skip
    with socket.create_connection((HOST, port), timeout=min(timeout, 3)) as wire:
        wire.settimeout(timeout)
        wire.sendall(json.dumps(request).encode("utf-8") + b"\n")
        answer = b""
        while not answer.endswith(b"\n"):
            part = wire.recv(1 << 20)
            if not part:
                raise ConnectionResetError("ArcGIS Pro closed the connection")
            answer += part
    return json.loads(answer.decode("utf-8"))


def instances(timeout: float = 60.0) -> list[dict]:
    """Every open ArcGIS Pro whose add-in answers."""
    found = []
    for port in _candidates():
        try:
            answer = _send(port, "status", {}, timeout)
        except (OSError, ValueError):
            continue
        found.append({"port": port, **(answer.get("result") or {"note": answer.get("error")})})
    return found


def not_here() -> UnsupportedCapabilityError:
    return UnsupportedCapabilityError(
        "arcgis_pro",
        "no open ArcGIS Pro answers. Open ArcGIS Pro 3.3 or later with a project. Without the add-in 'Urban "
        "Cad_Civil3D link' (Settings, Add-In Manager) run the setup file of the project's releases page again. "
        "drawing_export_gis writes a file for ArcGIS Pro without any of this",
    )


def _port() -> int:
    known = _candidates()
    if len(known) == 1:
        return known[0]
    found = instances() if known else []
    if not found:
        raise not_here()
    if len(found) > 1:
        listing = "; ".join(f"port {i['port']}: {i.get('project') or 'no project'}" for i in found)
        raise InvalidArgsError(
            f"several ArcGIS Pro are open ({listing}). Ask the user which one, then set ARCGIS_LINK_PORT to its "
            "port. Nothing was run"
        )
    return found[0]["port"]


def call(command: str, args: dict | None = None, timeout: float = 120.0) -> dict:
    """The add-in's answer to ``command``. Blocking."""
    try:
        answer = _send(_port(), command, args or {}, timeout)
    except TimeoutError as exc:
        raise ArcGISError(
            f"ArcGIS Pro did not answer {command} in {timeout:g} s: it is busy, or it asks the user something. "
            "Look at the project before sending a change again"
        ) from exc
    except ConnectionResetError as exc:
        raise ArcGISError(
            f"ArcGIS Pro closed the connection during {command}; look at the project before repeating it"
        ) from exc
    except OSError as exc:
        raise not_here() from exc
    if answer.get("ok"):
        return answer["result"]
    if answer.get("kind") == "args":
        raise InvalidArgsError(answer["error"])
    raise ArcGISError(str(answer.get("error")))
