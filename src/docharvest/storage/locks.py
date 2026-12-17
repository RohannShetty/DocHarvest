"""Per-domain filesystem lockfiles.

Extracted from :mod:`docharvest.storage.manager` so lock ownership — path
naming, liveness probing, and the canonical domain recorded inside the file —
lives in one small, testable module.
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

from docharvest.identity import canonical_domain

from .path_names import domain_to_path_name

#: Default age after which an unreferenced lock file is treated as abandoned.
LOCK_STALE_SECONDS = 15 * 60


def _process_state(pid: int) -> str:
    """Windows liveness probe returning ``"running" | "not_running" | "unknown"``.

    Access-denied means the process exists but cannot be interrogated, so it
    must never be reported as dead (that would let a second capture steal a
    live lock). Errors are ``"unknown"`` for the same conservative reason.
    """
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        SYNCHRONIZE = 0x00100000
        open_process = kernel32.OpenProcess
        open_process.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        open_process.restype = ctypes.c_void_p
        handle = open_process(
            PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, False, pid
        )
        if not handle:
            err = kernel32.GetLastError()
            ERROR_ACCESS_DENIED = 5
            if err == ERROR_ACCESS_DENIED:
                return "running"  # exists; we just cannot interrogate it
            return "not_running"  # ERROR_INVALID_PARAMETER (87) and friends
        get_exit_code = kernel32.GetExitCodeProcess
        get_exit_code.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        get_exit_code.restype = ctypes.c_int
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [ctypes.c_void_p]
        close_handle.restype = ctypes.c_int
        exit_code = ctypes.c_ulong()
        STILL_ACTIVE = 259
        try:
            if get_exit_code(handle, ctypes.byref(exit_code)):
                alive = exit_code.value == STILL_ACTIVE
            else:
                alive = True  # cannot interrogate: do not authorize lock theft
        finally:
            close_handle(handle)
        return "running" if alive else "not_running"
    except Exception:
        return "unknown"


def is_process_running(pid: int) -> bool:
    """Check whether a process with the given PID is currently active."""
    if pid <= 0:
        return False
    if sys.platform == "win32":
        # Conservative: "unknown" counts as running so a probe error never
        # authorizes stealing a live lock.
        return _process_state(pid) != "not_running"
    else:
        try:
            os.kill(pid, 0)
            return True
        except (OSError, ProcessLookupError):
            return False


class LockHeldError(RuntimeError):
    """Raised when another process holds the per-domain lock."""


class DomainLock:
    """Filesystem lockfile serialising captures for one domain.

    The lock file lives at ``<base>/locks/<domain>.lock`` and is created with
    ``O_CREAT | O_EXCL`` (atomic on Windows and POSIX). Locks older than
    :data:`LOCK_STALE_SECONDS` or owned by dead processes are automatically
    recovered.

    The file records the **canonical** domain (``localhost:3000``), not the
    sanitized directory stem (``localhost_3000``), so status readers can match
    port-qualified domains back to the caller's input.
    """

    def __init__(self, base_dir: str | Path, domain: str,
                 stale_seconds: float = LOCK_STALE_SECONDS):
        self.base = Path(base_dir)
        self.domain = canonical_domain(domain) or str(domain)
        self.stale_seconds = stale_seconds
        self.path = self.base / "locks" / f"{domain_to_path_name(self.domain)}.lock"
        self._acquired = False

    def acquire(self) -> "DomainLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = (
            f"pid={os.getpid()} at={time.strftime('%Y-%m-%dT%H:%M:%S')} "
            f"domain={self.domain}\n"
        )
        transient_retries = 0
        stale_retries = 0
        while True:
            try:
                fd = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except PermissionError:
                # Windows sharing violation: a contender is creating/deleting
                # the lock file right now. Retry briefly rather than surfacing
                # a permission error to the caller.
                transient_retries += 1
                if transient_retries > 200:
                    raise LockHeldError(
                        f"Could not acquire the lock for '{self.domain}' "
                        f"(lock: {self.path}) after repeated contention."
                    ) from None
                time.sleep(0.005)
                continue
            except FileExistsError:
                if self._is_stale():
                    # Steal the abandoned / dead lock and retry up to a bounded limit.
                    stale_retries += 1
                    if stale_retries > 20:
                        raise LockHeldError(
                            f"Could not reclaim stale lock for '{self.domain}' "
                            f"(lock: {self.path}) after repeated attempts."
                        ) from None
                    try:
                        self.path.unlink()
                    except FileNotFoundError:
                        pass
                    except OSError:
                        time.sleep(0.005)
                    continue
                raise LockHeldError(
                    f"Another DocHarvest run appears to be capturing "
                    f"'{self.domain}' (lock: {self.path}). "
                    f"If this is wrong, delete the lock file or click Force Reset."
                ) from None
            else:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write(payload)
                self._acquired = True
                return self

    def _is_stale(self) -> bool:
        if not self.path.exists():
            return True
        try:
            stat = self.path.stat()
            age = time.time() - stat.st_mtime
        except OSError:
            return True

        if age > self.stale_seconds:
            return True

        try:
            content = self.path.read_text(encoding="utf-8", errors="replace")
            m_pid = re.search(r"pid=(\d+)", content)
            if m_pid:
                pid = int(m_pid.group(1))
                if pid != os.getpid() and not is_process_running(pid):
                    # Process died without releasing lock -> reclaim immediately
                    return True
        except Exception:
            # An unreadable lock is not proof of death: fall back to the mtime
            # staleness window rather than stealing a possibly-live lock.
            return age > self.stale_seconds

        return False

    def get_info(self) -> dict | None:
        """Return metadata about the current lock holder, or None if unlocked."""
        if not self.path.exists():
            return None
        try:
            text = self.path.read_text(encoding="utf-8", errors="replace")
            m_pid = re.search(r"pid=(\d+)", text)
            m_at = re.search(r"at=([^\s]+)", text)
            m_domain = re.search(r"domain=(\S+)", text)
            pid = int(m_pid.group(1)) if m_pid else None
            timestamp = m_at.group(1) if m_at else ""
            # Prefer the canonical domain recorded in the file; older locks
            # without it fall back to the sanitized stem the caller passed.
            domain = m_domain.group(1) if m_domain else self.domain
            age = round(time.time() - self.path.stat().st_mtime, 1)
            is_active = is_process_running(pid) if pid is not None else False
            return {
                "domain": domain,
                "path": str(self.path),
                "pid": pid,
                "acquired_at": timestamp,
                "age_seconds": age,
                "is_active": is_active,
                "is_stale": age > self.stale_seconds or (pid is not None and not is_active and pid != os.getpid()),
                "owned_by_current_process": pid == os.getpid(),
            }
        except Exception:
            return None

    def release(self) -> None:
        if not self._acquired:
            return
        # Windows briefly refuses to delete a file another thread is reading
        # (the staleness probe in `_is_stale`). Retry for a bounded window so
        # a contended release cannot leak the lock and wedge the domain.
        for attempt in range(50):
            try:
                self.path.unlink()
                break
            except FileNotFoundError:
                break
            except OSError:
                if attempt == 49:
                    break
                time.sleep(0.02)
        self._acquired = False

    def __enter__(self) -> "DomainLock":
        return self.acquire()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()
