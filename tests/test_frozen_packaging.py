"""Check data-file inputs to the release PyInstaller invocation."""

import os
from pathlib import Path
from subprocess import CompletedProcess
from types import SimpleNamespace

import pytest

import build_exe


@pytest.mark.parametrize(("platform", "separator"), [("linux", ":"), ("win32", ";")])
def test_frozen_bundle_includes_catalog_and_skill(monkeypatch, tmp_path, platform, separator):
    monkeypatch.setenv("DOCHARVEST_SKIP_FRONTEND_BUILD", "1")
    monkeypatch.setattr(build_exe, "ROOT", str(tmp_path))
    monkeypatch.setattr(
        build_exe, "sys", SimpleNamespace(platform=platform, executable="python")
    )
    commands = []

    def capture_command(cmd, *, cwd):
        assert cwd == str(tmp_path)
        commands.append(cmd)
        return CompletedProcess(cmd, 0)

    monkeypatch.setattr(build_exe.subprocess, "run", capture_command)

    assert build_exe.build() == 0
    (cmd,) = commands
    assert cmd[:3] == ["python", "-m", "PyInstaller"]
    bundle_data = {cmd[i + 1] for i, value in enumerate(cmd) if value == "--add-data"}
    package_path = Path(tmp_path) / "src" / "docharvest"
    assert f"{os.fspath(package_path / 'compatibility.json')}{separator}docharvest" in bundle_data
    assert f"{os.fspath(package_path / 'gui' / 'web')}{separator}docharvest/gui/web" in bundle_data
    skill_path = package_path / "skills" / "docharvest" / "SKILL.md"
    assert f"{skill_path}{separator}docharvest/skills/docharvest" in bundle_data
