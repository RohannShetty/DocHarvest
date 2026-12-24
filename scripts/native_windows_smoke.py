"""Smoke the exact Windows onefile candidate against synthetic loopback docs.

No browser launch, release action, external capture, or existing library.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from gui_browser_smoke import fixture

ROOT = Path(__file__).resolve().parents[1]


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def candidate_environment(root: Path) -> dict[str, str]:
    # Keep only OS essentials. Do not pass inherited tokens, proxy settings,
    # GitHub credentials, or any existing DocHarvest configuration to the EXE.
    keep = {
        "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATH", "PATHEXT",
        "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432",
        "PROCESSOR_ARCHITECTURE", "NUMBER_OF_PROCESSORS",
    }
    env = {key: value for key, value in os.environ.items() if key.upper() in keep}
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
        directory = root / key
        directory.mkdir()
        env[key] = str(directory)
    env.update(DOCHARVEST_HOME=str(root / "library"), NO_PROXY="127.0.0.1,localhost",
               no_proxy="127.0.0.1,localhost")
    return env


def run_cli(exe: Path, args: list[str], *, cwd: Path, env: dict[str, str]) -> str:
    result = subprocess.run(
        [str(exe), *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, encoding="utf-8", timeout=90,
    )
    if result.returncode != 0:
        print(result.stdout, file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"{args[0]} failed with exit {result.returncode}")
    return result.stdout


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    require(sys.platform == "win32", "Native Windows runner required")
    source = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, encoding="utf-8"
    ).strip()
    require(source == args.source and len(source) == 40, "Wrong source checkout")
    exe = args.exe.resolve(strict=True)
    require(exe == (ROOT / "dist" / "docharvest.exe").resolve(), "Wrong executable")
    with exe.open("rb") as stream:
        require(stream.read(2) == b"MZ", "Expected Windows executable header")
    original_hash = sha256(exe)
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    require(not args.receipt.exists(), "Refusing stale receipt")

    with TemporaryDirectory(prefix="docharvest-native-") as directory:
        temp = Path(directory)
        env = candidate_environment(temp)
        version_out = run_cli(exe, ["--version"], cwd=temp, env=env)
        require(version_out.strip() == f"DocHarvest {version} (package: docharvest)",
                "Frozen executable reported wrong version")
        help_out = run_cli(exe, ["--help"], cwd=temp, env=env)
        require(all(command in help_out for command in ("capture", "search", "gui", "mcp")),
                "Frozen CLI help missing commands")
        output = temp / "capture"
        with fixture("good") as server:
            url = server.url
            capture_out = run_cli(
                exe, ["capture", url, "--output", "local", "--output-dir", str(output),
                      "--no-snapshot", "--max-pages", "4", "--workers", "1"],
                cwd=temp, env=env,
            )
        report = output / "capture-report.json"
        book = output / "book.md"
        require(report.is_file() and book.is_file(), "Frozen capture output missing")
        details = json.loads(report.read_text(encoding="utf-8"))
        require(
            details["source_url"] == url and details["status"] == "complete"
            and details["captured"] == 2 and details["failed"] == 0
            and details["failed_urls"] == [],
            "Frozen capture did not complete both fixture pages",
        )
        markdown = book.read_text(encoding="utf-8")
        require(all(value in markdown for value in (
            "Fixture entry", "Exact source guide",
            "Synthetic source-linked documentation explains fixture behavior",
        )), "Frozen book missing fixture content")
        require(len(list((output / "pages").rglob("*.md"))) == 2,
                "Frozen capture did not write exactly two Markdown pages")
        require(re.search(r"Pages:\s+2\b", capture_out) is not None,
                "Frozen CLI reported wrong page count")
        require(sha256(exe) == original_hash, "Executable changed during smoke")
        receipt = {
            "status": "passed",
            "source_commit": source,
            "expected_source_commit": args.source,
            "event_commit": os.environ.get("GITHUB_SHA"),
            "version": version,
            "executable": exe.name,
            "exe_sha256": original_hash,
            "exe_bytes": exe.stat().st_size,
            "python": sys.version.split()[0],
            "pyinstaller": importlib.metadata.version("pyinstaller"),
            "pyinstaller_hooks": importlib.metadata.version("pyinstaller-hooks-contrib"),
            "fixture": "loopback-only",
            "captured_pages": 2,
            "capture_report_sha256": sha256(report),
            "book_sha256": sha256(book),
            "scope": "native Windows CLI startup and synthetic loopback capture only",
        }
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    with args.receipt.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
    print("Native Windows executable: version, help and complete two-page loopback capture passed.")


if __name__ == "__main__":
    main()
