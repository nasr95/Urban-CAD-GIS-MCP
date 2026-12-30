"""The general tools work in the same Civil 3D as the plugin tools.

Windows registers only the first AutoCAD started under its ProgID, so
``GetActiveObject`` cannot reach a Civil 3D opened after a plain AutoCAD: the
``c3d_*`` tools (TCP to the plugin) worked in Civil 3D while the general tools
kept the plain one. The plugin now lists its application in the Running Object
Table and the COM backend prefers that one.

Nothing here connects to AutoCAD: the applications are fakes. One test uses the
real Running Object Table with a Python object, on Windows only.
"""

from __future__ import annotations

import sys
import types

import pytest

import config
from backends import com_backend as cb
from backends import plugin_instance
from backends.document_guard import ActiveDocumentChangedError
from civil3d import bridge

PLAIN_PID, CIVIL_PID = 111, 222


class _App:
    def __init__(self, pid):
        self.pid = pid
        self.HWND = pid * 10
        doc = types.SimpleNamespace(Name="a.dwg", FullName="C:\\a.dwg")
        self.Documents = types.SimpleNamespace(Count=1)
        self.ActiveDocument = doc


@pytest.fixture
def seat(monkeypatch):
    """A running plain AutoCAD that ``GetActiveObject`` finds; no plugin listing yet."""
    plain, civil = _App(PLAIN_PID), _App(CIVIL_PID)
    listed: dict = {}
    monkeypatch.setattr(cb, "_COM_STATE", {})
    monkeypatch.setattr(cb, "_JOB_STATE", types.SimpleNamespace())
    monkeypatch.setattr(cb, "_COM_IMPORTS_OK", True)
    monkeypatch.setattr(
        cb,
        "win32com",
        types.SimpleNamespace(client=types.SimpleNamespace(GetActiveObject=lambda _p: plain)),
        raising=False,
    )
    monkeypatch.setattr(
        cb,
        "win32process",
        types.SimpleNamespace(GetWindowThreadProcessId=lambda hwnd: (0, hwnd // 10)),
        raising=False,
    )
    monkeypatch.setattr(cb.seat, "register_once", lambda _pid: None)
    monkeypatch.setattr(config.settings, "plugin_tools", "auto")
    monkeypatch.delenv("CAD_PROGID", raising=False)
    monkeypatch.setattr(plugin_instance, "published", lambda: dict(listed))
    monkeypatch.setattr(plugin_instance, "bind", lambda moniker: moniker)
    monkeypatch.setattr(bridge, "PORT", None)
    monkeypatch.setattr(bridge, "_chosen", None)

    def civil_appears(port=8765, app=civil, pid=CIVIL_PID):
        listed[port] = (pid, app)

    return types.SimpleNamespace(plain=plain, civil=civil, civil_appears=civil_appears)


def test_without_a_listing_the_running_autocad_is_used(seat):
    assert cb._acad_app() is seat.plain
    assert cb._acad_app() is seat.plain


def test_a_first_attach_takes_the_listed_civil3d(seat):
    seat.civil_appears()
    assert cb._acad_app() is seat.civil


def test_a_civil3d_opened_later_replaces_the_cached_autocad(seat):
    assert cb._acad_app() is seat.plain
    seat.civil_appears()
    assert cb._acad_app() is seat.civil


def test_the_bound_drawing_is_never_switched_silently(seat):
    backend = cb.ComBackend.__new__(cb.ComBackend)
    plain_identity = cb._app_identity(cb._acad_app())
    backend._bound = {
        "app": plain_identity,
        "name": "a.dwg",
        "full_name": "C:\\a.dwg",
        "document_id": "d1",
    }
    backend._bound_view = lambda: {"name": "a.dwg"}
    backend._view_of = lambda key, application: {"name": key[0]}
    seat.civil_appears()
    with pytest.raises(ActiveDocumentChangedError):
        backend._guard(cb._acad_app())


def test_a_job_keeps_the_application_it_started_with(seat, monkeypatch):
    guard = types.SimpleNamespace(touched=False)
    monkeypatch.setattr(cb, "_JOB_STATE", types.SimpleNamespace(guard=guard))
    assert cb._acad_app() is seat.plain
    seat.civil_appears()
    assert cb._acad_app() is seat.plain, "the job already holds a document of this application"
    guard.touched = False  # the next job
    assert cb._acad_app() is seat.civil


@pytest.mark.parametrize("choice", ["CAD_PROGID", "PLUGIN_TOOLS"])
def test_the_operator_s_choice_is_kept(seat, monkeypatch, choice):
    if choice == "CAD_PROGID":
        monkeypatch.setenv("CAD_PROGID", "BricscadApp.AcadApplication")
    else:
        monkeypatch.setattr(config.settings, "plugin_tools", "off")
    seat.civil_appears()
    assert cb._acad_app() is seat.plain


def test_with_several_the_one_the_plugin_tools_talk_to_wins(seat, monkeypatch):
    other = _App(333)
    seat.civil_appears(8765)
    seat.civil_appears(8766, other, 333)
    assert cb._acad_app() is seat.plain, "none chosen yet: nothing to follow"
    monkeypatch.setattr(bridge, "_chosen", 8766)
    assert cb._acad_app() is other


def test_a_chosen_civil3d_that_lists_nothing_is_not_swapped_for_another(seat, monkeypatch):
    seat.civil_appears(8766)
    monkeypatch.setattr(bridge, "_chosen", 8765)  # an older plugin on 8765
    assert cb._acad_app() is seat.plain


@pytest.mark.skipif(sys.platform != "win32", reason="the Running Object Table is Windows'")
def test_the_listing_is_read_from_the_running_object_table():
    pythoncom = pytest.importorskip("pythoncom")
    from win32com.server.util import wrap

    class Listed:
        _public_methods_ = ["Ping"]

        def Ping(self):  # noqa: N802 - a COM method name
            return "pong"

    pythoncom.CoInitialize()
    table = pythoncom.GetRunningObjectTable()
    # port 1 is outside the plugin's range: a server running beside the tests never picks it
    moniker = pythoncom.CreateItemMoniker("!", "UrbanCad.AutoCAD:1:4242")
    cookie = table.Register(1, wrap(Listed()), moniker)
    try:
        pid, found = plugin_instance.published()[1]
        assert pid == 4242
        assert plugin_instance.bind(found).Ping() == "pong"
        table.Revoke(cookie)
        cookie = None
        assert 1 not in plugin_instance.published()
    finally:
        if cookie is not None:
            table.Revoke(cookie)
        pythoncom.CoUninitialize()
