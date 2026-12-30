"""Which AutoCAD the plugin tools talk to, so the general tools work in it too.

Windows registers only the first AutoCAD started under its ProgID, so
``GetActiveObject`` cannot reach a Civil 3D opened after a plain AutoCAD. The
plugin lists its own application in the Running Object Table under
``!UrbanCad.AutoCAD:<port>:<pid>`` (``civil3d-plugin/Util/RotListing.cs``).
COM thread only, like every COM call.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import config

log = logging.getLogger(__name__)

_NAME = re.compile(r"!UrbanCad\.AutoCAD:(\d+):(\d+)$")


def published() -> dict[int, tuple[int, Any]]:
    """``port -> (process id, moniker)`` of every AutoCAD a plugin has listed."""
    import pythoncom

    context = pythoncom.CreateBindCtx(0)
    found: dict[int, tuple[int, Any]] = {}
    for moniker in pythoncom.GetRunningObjectTable():
        try:
            listed = _NAME.match(moniker.GetDisplayName(context, None))
        except Exception:  # another program's moniker that cannot name itself
            continue
        if listed:
            found[int(listed[1])] = (int(listed[2]), moniker)
    return found


def bind(moniker: Any) -> Any:
    """The Application object behind a listing."""
    import pythoncom
    import win32com.client

    listed = pythoncom.GetRunningObjectTable().GetObject(moniker)
    return win32com.client.Dispatch(listed.QueryInterface(pythoncom.IID_IDispatch))


def target() -> tuple[int, Any] | None:
    """``(process id, moniker)`` of the AutoCAD to work in, or None to leave the choice to Windows.

    None with another ``CAD_PROGID`` or ``PLUGIN_TOOLS=off``, with nothing
    listed, and with several listed until the plugin tools have chosen one.
    """
    if config.settings.cad_progid != config.DEFAULT_CAD_PROGID:
        return None
    if config.settings.plugin_tools == "off":
        return None
    try:
        listed = published()
    except Exception as exc:  # no listing is not a reason to fail a call
        log.debug("The Running Object Table could not be read: %s", exc)
        return None
    if not listed:
        return None
    from civil3d import bridge

    port = bridge.PORT or bridge._chosen
    if port:
        return listed.get(port)
    return next(iter(listed.values())) if len(listed) == 1 else None
