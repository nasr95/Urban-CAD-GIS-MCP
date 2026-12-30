"""Ramp and stair sizes and the command that starts Civil 3D (no Civil 3D needed)."""

import json
from pathlib import Path

from civil3d import sitework_lib


def refused(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_ramp_stairs_and_launch(monkeypatch, tmp_path):
    r = sitework_lib.ramp(1.0)
    assert r["runs"] == 2 and r["intermediate_landings"] == 1, r
    assert r["sloped_length"] == 12.0 and r["total_length_with_end_landings"] == 16.5, r
    assert refused(sitework_lib.ramp, 0)
    s = sitework_lib.stairs(1.5)
    assert s["risers"] == 10 and s["riser"] == 0.15 and s["tread"] == 0.33 and s["flights"] == 1, s
    assert s["horizontal_length"] == 2.97, s
    s = sitework_lib.stairs(3.0)
    assert s["risers"] == 20 and s["flights"] == 2 and s["horizontal_length"] == 7.44, s

    root = Path(tmp_path)
    acad = root / "Autodesk" / "AutoCAD 2026"
    (acad / "C3D").mkdir(parents=True)
    (acad / "acad.exe").write_bytes(b"")
    dwg = root / "a.dwg"
    dwg.write_bytes(b"")
    monkeypatch.setenv("ProgramW6432", str(root))
    monkeypatch.setenv("LOCALAPPDATA", str(root / "local"))
    cmd = sitework_lib.launch_command(str(dwg))
    assert cmd[0].endswith("acad.exe") and cmd[-1] == str(dwg) and "<<C3D_Metric>>" in cmd, cmd
    assert refused(sitework_lib.launch_command, str(root / "missing.dwg"))
    assert refused(sitework_lib.launch_command, str(acad / "acad.exe"))
    # A recorded program outside Program Files\Autodesk is never started.
    other = root / "elsewhere"
    other.mkdir()
    (other / "acad.exe").write_bytes(b"")
    (root / "local" / "Civil3DMcp").mkdir(parents=True)
    record = root / "local" / "Civil3DMcp" / "launch.json"
    record.write_text(json.dumps({"exe": (other / "acad.exe").as_posix(), "args": ["/x"]}))
    assert sitework_lib.launch_command()[0] == str((acad / "acad.exe").resolve())
    record.write_text(
        json.dumps(
            {"exe": (acad / "acad.exe").as_posix(), "args": ["/product", "C3D", "/b", "x.scr"]}
        )
    )
    assert sitework_lib.launch_command()[1:] == ["/product", "C3D"]


def test_launch_always_starts_civil3d(monkeypatch, tmp_path):
    """A recorded start without /product C3D would open plain AutoCAD."""
    root = Path(tmp_path)
    old, new, plain = (root / "Autodesk" / f"AutoCAD {year}" for year in (2026, 2027, 2028))
    for folder in (old, new, plain):
        folder.mkdir(parents=True)
        (folder / "acad.exe").write_bytes(b"")
    (old / "C3D").mkdir()
    (new / "C3D").mkdir()
    monkeypatch.setenv("ProgramW6432", str(root))
    monkeypatch.setenv("LOCALAPPDATA", str(root / "local"))
    record = root / "local" / "Civil3DMcp" / "launch.json"
    record.parent.mkdir(parents=True)

    def started(folder, args):
        record.write_text(json.dumps({"exe": (folder / "acad.exe").as_posix(), "args": args}))
        return sitework_lib.launch_command()

    def civil(folder):
        exe = str((folder / "acad.exe").resolve())
        dbx = str((folder / "AecBase.dbx").resolve())
        return [exe, "/ld", dbx, "/p", "<<C3D_Metric>>", "/product", "C3D"]

    # No product switch, or another product: the same release is started as Civil 3D.
    assert started(old, []) == civil(old)
    assert started(old, ["/product", "ACA"]) == civil(old)
    # A recorded AutoCAD without Civil 3D gives way to the newest release that has it.
    assert started(plain, []) == civil(new)
    # A recorded Civil 3D start is kept as it was, whatever the case of the product.
    assert started(old, ["/p", "Mine", "/product", "c3d"])[1:] == ["/p", "Mine", "/product", "c3d"]
