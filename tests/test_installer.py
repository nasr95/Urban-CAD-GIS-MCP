"""The one-click installer, ``scripts/installer/Urban-Cad-Setup.cmd``.

Its functions run in Windows PowerShell with every folder it writes to moved into
``tmp_path``. Nothing here downloads, and no real program's settings are touched.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SETUP = ROOT / "scripts" / "installer" / "Urban-Cad-Setup.cmd"

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell")


def _constant(name: str) -> str:
    match = re.search(rf"^\${name} = '([^']+)'", SETUP.read_text(encoding="utf-8"), re.MULTILINE)
    assert match, name
    return match.group(1)


def test_it_installs_this_version() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert _constant("Version") == pyproject["project"]["version"]
    for name in ("PluginSha", "ArcGISSha", "UvSha"):
        assert re.fullmatch(r"[0-9a-f]{64}", _constant(name))


def test_cmd_can_read_it() -> None:
    # A byte order mark breaks the first batch line; bare LF breaks cmd's parser.
    assert not SETUP.read_bytes().startswith(b"\xef\xbb\xbf")
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    assert "scripts/installer/*.cmd text eol=crlf" in attributes


@pytest.fixture
def machine(tmp_path: Path):
    """A made-up user (with an Arabic name) and a way to run the installer's functions as them."""
    home = tmp_path / "مهندس تجريبي"
    folders = {
        "USERPROFILE": home,
        "APPDATA": home / "AppData" / "Roaming",
        "LOCALAPPDATA": home / "AppData" / "Local",
    }
    for folder in folders.values():
        folder.mkdir(parents=True, exist_ok=True)

    def run(code: str) -> str:
        env = {k: v for k, v in os.environ.items() if k.upper() != "CODEX_HOME"}
        env |= {k: str(v) for k, v in folders.items()}
        env |= {"SETUP_FILE": str(SETUP), "SETUP_MODE": "library"}
        load = ". ([scriptblock]::Create([IO.File]::ReadAllText($env:SETUP_FILE)))"
        script = f"[Console]::OutputEncoding = [Text.Encoding]::UTF8; {load}; {code}"
        done = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            env=env,
            capture_output=True,
            encoding="utf-8",
            timeout=60,
        )
        assert done.returncode == 0, done.stderr
        return done.stdout.strip()

    run.home = home  # type: ignore[attr-defined]
    return run


def _desktop(machine) -> Path:
    path = machine.home / "AppData" / "Roaming" / "Claude" / "claude_desktop_config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@windows_only
def test_desktop_settings_keep_everything_else(machine) -> None:
    path = _desktop(machine)
    before = {
        "theme": "داكن",
        "mcpServers": {
            "other": {"command": "node", "args": ["one"], "env": {}},
            "urban-cad-civil3d": {
                "command": "uvx",
                "args": ["old"],
                "env": {"CAD_VERSION": "2024"},
            },
        },
    }
    path.write_text(json.dumps(before, ensure_ascii=False), encoding="utf-8")
    machine("Get-DesktopSettings | ForEach-Object { Set-JsonEntry $_ }")
    after = json.loads(path.read_text(encoding="utf-8"))
    ours = after["mcpServers"].pop("urban-cad-civil3d")
    before["mcpServers"].pop("urban-cad-civil3d")
    assert after == before
    assert ours["command"].endswith(rf".urban-cad-mcp\{_constant('Version')}\bin\autocad-mcp.exe")
    assert ours["args"] == []
    assert ours["env"] == {"DISCOVERY_MODE": "search", "CAD_VERSION": "2024"}
    (backup,) = path.parent.glob("*.bak")
    assert "old" in backup.read_text(encoding="utf-8")


@windows_only
def test_broken_desktop_settings_are_left_alone(machine) -> None:
    path = _desktop(machine)
    path.write_text('{"mcpServers": {', encoding="utf-8")
    said = machine("function Get-ClaudeCode {}; Connect-Assistants")
    assert said.startswith("!") and "Claude Desktop" in said
    assert path.read_text(encoding="utf-8") == '{"mcpServers": {'


@windows_only
def test_store_copy_is_written_only_when_it_exists(machine) -> None:
    store = machine.home / "AppData" / "Local" / "Packages" / "Claude_abc"
    store.mkdir(parents=True)
    assert len(machine("Get-DesktopSettings").splitlines()) == 1
    private = store / "LocalCache" / "Roaming" / "Claude" / "claude_desktop_config.json"
    private.parent.mkdir(parents=True)
    private.write_text("{}", encoding="utf-8")
    assert machine("Get-DesktopSettings").splitlines()[1] == str(private)


@windows_only
def test_codex_settings_keep_everything_else(machine) -> None:
    path = machine.home / ".codex" / "config.toml"
    path.parent.mkdir()
    path.write_text(
        '# تعليق\nmodel = "x"\n\n[mcp_servers.urban-cad-civil3d]\ncommand = "uvx"\n'
        '[mcp_servers.urban-cad-civil3d.env]\nCAD_VERSION = "2026"\n\n'
        '[mcp_servers.urban-cad-civil3d-other]\ncommand = "keep"\n\n[projects.\'d:\\a\']\ntrust = "yes"\n',
        encoding="utf-8",
    )
    machine("Get-CodexSettings | ForEach-Object { Set-TomlEntry $_; Set-TomlEntry $_ }")
    text = path.read_text(encoding="utf-8")
    after = tomllib.loads(text)
    ours = after["mcp_servers"].pop("urban-cad-civil3d")
    assert text.startswith("# تعليق\n")
    assert after == {
        "model": "x",
        "mcp_servers": {"urban-cad-civil3d-other": {"command": "keep"}},
        "projects": {"d:\\a": {"trust": "yes"}},
    }
    assert ours["command"].startswith(str(machine.home))
    assert ours["env"] == {"DISCOVERY_MODE": "search", "CAD_VERSION": "2026"}


@windows_only
def test_no_assistant_is_a_warning(machine) -> None:
    assert machine("function Get-ClaudeCode {}; Connect-Assistants").startswith("!")


@windows_only
def test_only_the_file_with_its_hash_is_used(machine) -> None:
    # On GitHub this starts from PowerShell 7, where Windows PowerShell has no Get-FileHash.
    source = machine.home / "source.zip"
    source.write_bytes(b"the plugin")
    target = machine.home / "got.zip"
    get = f"Get-VerifiedFile '{source.as_uri()}'"
    right = hashlib.sha256(b"the plugin").hexdigest()
    said = machine(
        f"{get} '{right}' '{target}'; Test-Path '{target}'; "
        f"try {{ {get} ('0' * 64) '{target}'; 'used' }} catch {{ [string]$_ }}"
    )
    assert said.startswith("True")
    assert "غير مطابق" in said
    assert not target.exists()


def test_it_does_not_take_the_modules_of_powershell_7() -> None:
    header = SETUP.read_text(encoding="utf-8").split("#>")[0]
    assert 'set "PSModulePath="' in header


@windows_only
def test_a_failed_download_stops_before_the_settings(machine) -> None:
    said = machine(
        "function Install-Uv { 'x' }; function Install-Server { throw 'net' }; "
        "function Install-Plugin { throw 'ran' }; function Install-BlenderAddon { throw 'ran' }; function Install-ArcGISAddin { throw 'ran' }; function Connect-Assistants { throw 'ran' }; "
        "$s = New-State; Invoke-Setup $s; ($s.Steps | ForEach-Object { $_.Status }) -join ' '; $s.Result"
    )
    assert said.split() == ["ok", "fail", "skip", "skip", "skip", "skip", "fail"]


@windows_only
@pytest.mark.parametrize(
    ("products", "expected"),
    [
        ("Autodesk Civil 3D 2024 - English", "-"),
        ("AutoCAD 2026 - English", "-"),
        ("", "!"),
    ],
)
def test_the_plugin_is_left_out_without_civil_3d_2026(machine, products, expected) -> None:
    listed = (
        f"[pscustomobject]@{{ Name = '{products}'; Year = [int]('{products}' -replace '\\D*3D|\\D') }}"
        if products
        else ""
    )
    said = machine(
        f"function Get-CadProducts {{ {listed} }}; "
        "function Get-VerifiedFile { throw 'downloaded' }; Install-Plugin"
    )
    assert said.startswith(expected)


@windows_only
def test_a_server_that_does_not_answer_is_caught(machine) -> None:
    # The doctor passes on an install whose server cannot start, so the server itself is asked.
    answers = machine.home / "answers.cmd"
    answers.write_text('@set /p x=\n@echo {"result":{"serverInfo":{}}}\n', encoding="ascii")
    silent = machine.home / "silent.cmd"
    silent.write_text("@echo broken 1>&2\n@exit /b 1\n", encoding="ascii")
    said = machine(f"Test-Server '{answers}' 10; Test-Server '{silent}' 10")
    assert said.split() == ["True", "False"]


@windows_only
def test_a_private_copy_of_appdata_is_noticed(machine) -> None:
    # Claude Desktop from the Store: Windows sends the writes to Packages/<app>/LocalCache/Roaming.
    assert machine("Test-Redirected") == "False"
    private = machine.home / "AppData" / "Local" / "Packages" / "Claude_abc" / "LocalCache"
    private.mkdir(parents=True)
    link = private / "Roaming"
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(machine.home / "AppData" / "Roaming")],
        check=True,
        capture_output=True,
    )
    assert machine("Test-Redirected") == "True"


@windows_only
def test_blender_is_optional(machine) -> None:
    said = machine("function Get-Blenders {}; Install-BlenderAddon")
    assert said.startswith("-")


@windows_only
def test_python_can_print_an_arabic_path(machine) -> None:
    said = machine(
        f"(Invoke-Native '{sys.executable}' @('-c', 'import os; print(os.environ[\"USERPROFILE\"])')).Out"
    )
    assert said == str(machine.home)


@windows_only
def test_two_installations_wait_for_each_other(machine) -> None:
    # Seen on 2026-12-27: two assistants ran it at once, and one took the server's files from the other.
    marks = machine.home / "marks.txt"
    step = (
        f"{{ [IO.File]::AppendAllText('{marks}', \"$PID \"); Start-Sleep -Milliseconds 700; 'x' }}"
    )
    names = ("Uv", "Server", "Plugin", "BlenderAddon", "ArcGISAddin")
    code = "; ".join(f"function Install-{name} {step}" for name in names)
    code += f"; function Connect-Assistants {step}; $s = New-State; Invoke-Setup $s; $s.Result"
    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(machine, [code, code])) == ["ok", "ok"]
    order = marks.read_text(encoding="utf-8").split()
    assert len(order) == 12
    assert len(set(order[:6])) == 1 and len(set(order[6:])) == 1, order


@windows_only
def test_each_run_outside_has_its_own_files(machine) -> None:
    stub = machine.home / "stub.cmd"
    stub.write_text("@echo hello %1\n@exit /b 7\n", encoding="ascii")
    code = (
        f"$env:SETUP_FILE = '{stub}'; function Open-Outside($file) {{ & cmd.exe /c $file | Out-Null }}; "
        '$r = Start-Outside 1; "$($r.Code) $($r.Text)"'
    )
    with ThreadPoolExecutor(2) as pool:
        said = [text.split() for text in pool.map(machine, [code, code])]
    assert [text[:3] for text in said] == [["7", "hello", "/quiet"]] * 2


@windows_only
@pytest.mark.parametrize(
    ("release", "expected"), [("", "-"), ("[version]'3.2'", "-"), ("[version]'3.3'", "تم"), ("[version]'3.10'", "تم")]
)  # fmt: skip
def test_the_arcgis_add_in_goes_where_arcgis_pro_looks(machine, release, expected) -> None:
    folder = machine.home / "Documents" / "addin"
    said = machine(
        f"function Get-ArcGISPro {{ {release} }}; function Get-AddinFolder {{ '{folder}' }}; "
        "function Get-VerifiedFile($url, $sha, $path) { New-Item -Force $path -Value 'x' | Out-Null }; "
        "Install-ArcGISAddin"
    )
    assert said.startswith(expected)
    assert (folder / "UrbanCadArcGIS.esriAddinX").exists() == (expected == "تم")
