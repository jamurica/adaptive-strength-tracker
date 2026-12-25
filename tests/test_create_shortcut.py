"""The desktop shortcut for scripts/start.ps1. It is made in a temporary folder, never on the desktop."""

import json
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "create_shortcut.ps1"
ICON = ROOT / "scripts" / "ast.ico"
NAME = "Adaptive Strength Tracker.lnk"
windows = pytest.mark.skipif(sys.platform != "win32", reason="Shortcuts exist only on Windows.")


def powershell(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", *arguments],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )


def create(folder: Path) -> subprocess.CompletedProcess[str]:
    return powershell("-File", str(SCRIPT), "-Folder", str(folder))


def read(path: Path) -> dict[str, str]:
    command = (
        "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
        f"$l = (New-Object -ComObject Shell.Application).NameSpace('{path.parent}')"
        f".ParseName('{path.name}').GetLink; $icon = ''; $null = $l.GetIconLocation([ref]$icon); "
        "@{ target = $l.Path; arguments = $l.Arguments; folder = $l.WorkingDirectory; icon = $icon }"
        " | ConvertTo-Json"
    )
    return json.loads(powershell("-Command", command).stdout)


def test_the_icon_has_the_sizes_of_the_desktop_and_the_taskbar() -> None:
    data = ICON.read_bytes()
    reserved, kind, images = struct.unpack_from("<HHH", data)
    assert (reserved, kind) == (0, 1)
    entries = [struct.unpack_from("<BBBBHHII", data, 6 + 16 * index) for index in range(images)]
    assert {entry[0] or 256 for entry in entries} >= {16, 32, 48, 256}
    assert max(entry[7] + entry[6] for entry in entries) == len(data)


@windows
def test_the_shortcut_starts_this_copy_of_ast_and_can_be_made_again(tmp_path: Path) -> None:
    folder = tmp_path / "Pulpit z odstępem"
    folder.mkdir()
    for _ in range(2):
        result = create(folder)
        assert result.returncode == 0, result.stdout + result.stderr
    assert [item.name for item in folder.iterdir()] == [NAME]
    shortcut = read(folder / NAME)
    assert shortcut["target"].lower().endswith("powershell.exe")
    assert str(ROOT / "scripts" / "start.ps1") in shortcut["arguments"]
    assert Path(shortcut["folder"]) == ROOT
    assert Path(shortcut["icon"]) == ICON


@windows
def test_a_foreign_shortcut_and_a_missing_folder_are_refused(tmp_path: Path) -> None:
    path = tmp_path / NAME
    command = (
        f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{path}'); "
        "$s.TargetPath = 'C:\\Windows\\notepad.exe'; $s.Save()"
    )
    assert powershell("-Command", command).returncode == 0
    before = path.read_bytes()
    result = create(tmp_path)
    assert (result.returncode, "left alone" in result.stdout) == (1, True)
    assert path.read_bytes() == before
    missing = create(tmp_path / "missing")
    assert (missing.returncode, "There is no folder" in missing.stdout) == (1, True)
