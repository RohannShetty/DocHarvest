"""Python <-> JavaScript bridge for the Desktop GUI."""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import requests

from .. import __version__
from ..api import (
    CaptureOptions,
    ProgressEvent,
    capture,
    detect_site_versions,
)
from ..identity import canonical_domain
from ..io_utils import frontmatter_value, parse_frontmatter
from ..providers import detect_provider
from ..search.index import SearchIndex
from ..storage import StorageManager, domain_to_path_name

_ALLOWED_JS_CALLBACKS = frozenset({"onCaptureProgress", "onCaptureDone"})



class ApiBridge:
    def __init__(self, window=None, storage_manager=None) -> None:
        self._window = window
        self._storage = storage_manager or StorageManager()
        self._cancel_requested = False
        self._cancel_event = threading.Event()
        self._active_thread: threading.Thread | None = None
        # Guards the start/cancel/reset transitions on _active_thread so a
        # concurrent HTTP request (ThreadingHTTPServer) or a reset with a
        # still-alive worker cannot falsely replace or double-spawn workers.
        self._capture_state_lock = threading.Lock()
        self._last_run: dict[str, Any] | None = None
        # Phase 4 step 3: marshal _emit_to_js calls onto the UI thread.
        # PyWebView's `window.evaluate_js` must be called from the UI thread;
        # the capture worker thread used to call it directly, racing the
        # WebView2 message loop on Windows. The drain thread below
        # consumes the queue and is the only caller of evaluate_js.
        self._emit_queue: queue.Queue[tuple[str, Any]] = queue.Queue()
        self._emit_drain_stop = threading.Event()
        self._emit_drain_thread: threading.Thread | None = None
        self._event_listeners: list[Any] = []
        # Roots the app itself produced (export destinations) or exposes as
        # config locations; file-open/read calls may target these in addition
        # to the library base. Populated at runtime, never from client input.
        self._extra_roots: set[Path] = set()
        # Guards shared bridge state touched from multiple threads: the
        # ThreadingHTTPServer request threads, the capture worker thread, and
        # the emit-drain thread. Protects _extra_roots, _last_run, and
        # _event_listeners from concurrent reads/writes.
        self._state_lock = threading.Lock()

    def add_event_listener(self, listener: Any) -> None:
        """Register a callback (func_name, data) for progress and completion events."""
        with self._state_lock:
            if listener not in self._event_listeners:
                self._event_listeners.append(listener)

    def remove_event_listener(self, listener: Any) -> None:
        """Unregister a previously registered event listener."""
        with self._state_lock:
            if listener in self._event_listeners:
                self._event_listeners.remove(listener)

    def start_emit_drain(self) -> None:
        """Start the queue-drain thread (call once after window is set)."""
        if self._emit_drain_thread is not None and self._emit_drain_thread.is_alive():
            return
        self._emit_drain_stop.clear()
        self._emit_drain_thread = threading.Thread(
            target=self._drain_emit_queue,
            name="ApiBridge.emit-drain",
            daemon=True,
        )
        self._emit_drain_thread.start()

    def _drain_emit_queue(self) -> None:
        """Consume _emit_queue and call evaluate_js on the UI thread side."""
        while not self._emit_drain_stop.is_set():
            try:
                func_name, data = self._emit_queue.get(timeout=0.1)
            except queue.Empty:
                continue
            if self._window is None:
                continue
            if func_name not in _ALLOWED_JS_CALLBACKS:
                continue
            payload = json.dumps(data)
            js_code = f"if (window.{func_name}) {{ window.{func_name}({payload}); }}"
            try:
                self._window.evaluate_js(js_code)
            except Exception:
                # Swallow JS errors; emit is best-effort progress reporting.
                pass

    def _emit_to_js(self, func_name: str, data: Any) -> None:
        """Queue a JS callback for the drain thread to fire on the UI thread, and notify listeners.

        Safe to call from any thread (worker or UI). Returns immediately;
        actual evaluate_js happens on the drain thread.
        """
        with self._state_lock:
            listeners = list(self._event_listeners)
        for listener in listeners:
            try:
                listener(func_name, data)
            except Exception:
                pass

        if self._window is None:
            return
        try:
            self._emit_queue.put_nowait((func_name, data))
        except queue.Full:  # pragma: no cover - queue has no max size
            pass

    def set_window(self, window) -> None:
        self._window = window
        # Auto-start the emit-drain thread once a window is attached.
        self.start_emit_drain()

    def cleanup(self) -> None:
        """Called when WebView window closes or app exits."""
        self._cancel_requested = True
        self._cancel_event.set()
        if self._active_thread and self._active_thread.is_alive():
            self._active_thread.join(timeout=0.5)
        try:
            self._storage.clear_all_locks(force=False)
        except Exception:
            pass
        # Stop the drain thread.
        self._emit_drain_stop.set()
        if self._emit_drain_thread and self._emit_drain_thread.is_alive():
            self._emit_drain_thread.join(timeout=0.5)

    def detect(self, url: str) -> dict[str, Any]:
        """Detect the documentation provider and site versions for *url*."""
        url = url.strip()
        if not (url.startswith("http://") or url.startswith("https://")):
            return {"success": False, "error": "Enter a valid http(s) URL"}
        try:
            sess = requests.Session()
            sess.headers["User-Agent"] = f"docharvest/{__version__}"
            p = detect_provider(url, sess)
            provider_name = getattr(p, "name", "generic")
            evidence = getattr(p, "evidence", "") or f"Matched {provider_name} rules"

            site_versions = ()
            if hasattr(p, "discover_urls"):
                urls = p.discover_urls(url, sess)
                if urls:
                    site_versions = detect_site_versions(urls)

            return {
                "success": True,
                "url": url,
                "provider": provider_name,
                "evidence": evidence,
                "site_versions": list(site_versions),
            }
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def get_lock_status(self, domain: str | None = None) -> dict[str, Any]:
        """Query status of active locks and current worker thread."""
        try:
            all_locks = self._storage.list_active_locks()
            target_lock = None
            if domain:
                norm_domain = canonical_domain(domain)
                for l in all_locks:
                    if l.get("domain") == norm_domain:
                        target_lock = l
                        break

            return {
                "success": True,
                "active_locks": all_locks,
                "has_active_locks": len(all_locks) > 0,
                "domain_locked": target_lock is not None and not target_lock.get("is_stale"),
                "target_lock": target_lock,
                "is_worker_alive": bool(self._active_thread and self._active_thread.is_alive()),
            }
        except Exception as exc:
            return {"success": False, "error": str(exc), "active_locks": []}

    # ── Capture Execution ────────────────────────────────────────────────

    def start_capture(self, url: str, options: dict[str, Any]) -> dict[str, Any]:
        """Launch a capture job in a dedicated background worker thread."""
        raw_scope = options.get("path_scope") or ""
        parsed_scope = tuple(
            s.strip() for s in str(raw_scope).split(",") if s.strip()
        )
        raw_exclude = options.get("exclude_paths") or ""
        parsed_exclude = tuple(
            s.strip() for s in str(raw_exclude).split(",") if s.strip()
        )
        site_versions = options.get("site_versions")
        if isinstance(site_versions, (list, tuple)):
            site_versions = tuple(site_versions) if site_versions else None
        else:
            site_versions = None

        max_pages = options.get("max_pages")
        if max_pages is not None:
            try:
                max_pages = int(max_pages)
                if max_pages <= 0:
                    max_pages = None
            except (ValueError, TypeError):
                max_pages = None

        from ..utils.config import CAPTURE_DEFAULTS

        workers = int(options.get("workers", CAPTURE_DEFAULTS["workers"]) or CAPTURE_DEFAULTS["workers"])
        timeout = float(options.get("timeout", CAPTURE_DEFAULTS["timeout"]) or CAPTURE_DEFAULTS["timeout"])
        snapshot = bool(options.get("snapshot", True))
        render = bool(options.get("render", False))

        # The GUI defaults to library-only output (a deliberate safety choice:
        # never dump into the process CWD), unlike the CLI/capture default.
        output_mode = str(options.get("output_mode", "library") or "library")
        if output_mode not in ("library", "both", "local"):
            output_mode = "library"

        capture_opts = CaptureOptions(
            path_scope=parsed_scope,
            exclude_paths=parsed_exclude,
            site_versions=site_versions,
            max_pages=max_pages,
            workers=workers,
            timeout=timeout,
            snapshot=snapshot,
            output_mode=output_mode,
            render=render,
            cancel_check=lambda: self._cancel_event.is_set(),
        )

        if capture_opts.render:
            from ..utils.renderer import is_render_available

            if not is_render_available():
                return {
                    "success": False,
                    "error": (
                        "Headless rendering requires Playwright. Install with: "
                        'pip install "docharvest[render]" && playwright install chromium'
                    ),
                }

        def worker():
            start_time = time.monotonic()
            stats = {"discovered": 0, "downloaded": 0, "failed": 0}

            def on_progress(event: ProgressEvent):
                # `written` is the post-persistence event: the artifacts are
                # already on disk, so raising an abort here would report a
                # failure after a successful write. Only cancel before that.
                if event.kind != "written" and (
                    self._cancel_event.is_set() or self._cancel_requested
                ):
                    raise RuntimeError("Capture aborted by user")
                kind = event.kind
                if kind == "discovered":
                    stats["discovered"] = event.count or 0
                elif kind == "downloaded":
                    stats["downloaded"] += 1
                elif kind == "failed":
                    stats["failed"] += 1

                done_count = stats["downloaded"] + stats["failed"]
                total_count = max(stats["discovered"], done_count)
                percent = round((done_count / total_count) * 100) if total_count > 0 else 0
                percent = min(100, max(0, percent))

                self._emit_to_js(
                    "onCaptureProgress",
                    {
                        "kind": kind,
                        "url": event.url,
                        "title": event.title,
                        "size_kb": event.size_kb,
                        "message": event.message or (f"Downloaded: {event.title}" if kind == "downloaded" else f"Found: {event.url}"),
                        "count": event.count,
                        "done": done_count,
                        "downloaded": stats["downloaded"],
                        "failed": stats["failed"],
                        "discovered": stats["discovered"],
                        "total": total_count,
                        "percent": percent,
                        "elapsed": round(time.monotonic() - start_time, 1),
                    },
                )

            try:
                result = capture(url, capture_opts, progress=on_progress)
                duration = time.monotonic() - start_time

                # Emit warnings to JS progress log
                for warning_msg in result.warnings:
                    self._emit_to_js(
                        "onCaptureProgress",
                        {
                            "kind": "failed" if result.pages_captured == 0 else "warn",
                            "message": f"⚠ {warning_msg}",
                            "elapsed": round(duration, 1),
                        },
                    )

                last_run = {
                    "url": url,
                    "provider": result.provider,
                    "pages_captured": result.pages_captured,
                    "skipped": result.skipped,
                    "warnings": list(result.warnings),
                    "local_path": str(result.local_path) if result.local_path else None,
                    "library_path": str(result.library_path) if result.library_path else None,
                    "book_file": str(result.book_file) if result.book_file else None,
                    "manifest_file": str(result.manifest_file) if result.manifest_file else None,
                    "version_id": result.version_id,
                    "duration_s": round(duration, 2),
                    "stats": stats,
                }
                with self._state_lock:
                    self._last_run = last_run
                self._emit_to_js(
                    "onCaptureDone",
                    {
                        "success": result.pages_captured > 0,
                        "error": result.warnings[0] if (result.pages_captured == 0 and result.warnings) else None,
                        "result": last_run,
                        "pages_downloaded": result.pages_captured,
                        "stats": stats,
                    },
                )
            except Exception as exc:
                duration = time.monotonic() - start_time
                err_msg = str(exc)
                is_cancelled = "aborted" in err_msg.lower() or "cancel" in err_msg.lower()
                last_run = {
                    "url": url,
                    "error": err_msg,
                    "cancelled": is_cancelled,
                    "duration_s": round(duration, 2),
                    "stats": stats,
                }
                with self._state_lock:
                    self._last_run = last_run
                self._emit_to_js(
                    "onCaptureDone",
                    {
                        "success": False,
                        "error": err_msg,
                        "cancelled": is_cancelled,
                        "stats": stats,
                    },
                )

        with self._capture_state_lock:
            if self._active_thread and self._active_thread.is_alive():
                if self._cancel_requested:
                    self._active_thread.join(timeout=1.5)
                if self._active_thread.is_alive():
                    return {"success": False, "error": "A capture is already running"}
            self._cancel_requested = False
            self._cancel_event.clear()
            self._active_thread = threading.Thread(target=worker, daemon=True)
            self._active_thread.start()
        return {"success": True}

    def cancel_capture(self) -> dict[str, Any]:
        """Request the current capture to cancel immediately.

        Flag mutations happen under the same lock that start_capture uses to
        clear them, so a cancel can never be silently wiped mid-start; the
        (bounded) join stays outside the lock to avoid blocking state
        transitions on a slow worker.
        """
        with self._capture_state_lock:
            self._cancel_requested = True
            self._cancel_event.set()
            thread = self._active_thread
        if thread and thread.is_alive():
            thread.join(timeout=1.0)
        return {"success": True}

    def reset_capture(self) -> dict[str, Any]:
        """Request cancel, clear locks, and drop the worker reference only when it stopped.

        If the worker is still alive after the join times out it must keep
        its slot in ``_active_thread`` — clearing it would let a subsequent
        ``start_capture`` falsely replace the live worker and run two
        captures concurrently (sharing one cancel event). Its DomainLock is
        also preserved: force-clearing locks under a live worker would let
        another process acquire the domain and corrupt the capture.
        """
        with self._capture_state_lock:
            self._cancel_requested = True
            self._cancel_event.set()
            thread = self._active_thread
            still_running = bool(thread and thread.is_alive())
            if still_running:
                thread.join(timeout=1.0)
                still_running = thread.is_alive()
            if still_running:
                cleared = 0
            else:
                self._active_thread = None
                cleared = self._storage.clear_all_locks(force=False)
        return {
            "success": True,
            "cleared_locks": cleared,
            "worker_still_running": still_running,
        }


    # ── Library Management ───────────────────────────────────────────────

    def list_library(self) -> list[dict[str, Any]]:
        """List all captured domains with stats."""
        try:
            entries = []
            for meta in self._storage.list_domains():
                domain = meta.get("domain", "")
                versions = meta.get("versions") or []
                snapshot_versions = [v.get("version", "?") for v in reversed(versions)]
                entries.append(
                    {
                        "domain": domain,
                        "title": meta.get("title") or domain,
                        "url": meta.get("url", ""),
                        "provider": meta.get("provider", "generic"),
                        "pages": int(meta.get("total_pages", 0) or 0),
                        "size_bytes": int(meta.get("total_size_kb", 0) or 0) * 1024,
                        "last_crawled": meta.get("last_scraped", ""),
                        "snapshot_count": len(versions),
                        "snapshots": snapshot_versions,
                        "path": str(self._storage.domain_dir(domain)),
                    }
                )
            entries.sort(key=lambda e: e.get("last_crawled", ""), reverse=True)
            return entries
        except Exception:
            return []

    def get_library_doc(self, domain: str) -> dict[str, Any]:
        """Get the full book content and page tree for a domain."""
        try:
            doc_dir = self._storage.domain_dir(domain)
            book_path = doc_dir / "docs.md"
            if not book_path.exists():
                book_path = doc_dir / "book.md"

            book_content = (
                book_path.read_text(encoding="utf-8", errors="replace")
                if book_path.exists()
                else ""
            )

            pages_dir = doc_dir / "pages"
            pages_list = []
            if pages_dir.exists():
                for md_file in sorted(pages_dir.rglob("*.md")):
                    rel = md_file.relative_to(pages_dir).as_posix()
                    title = md_file.stem
                    try:
                        with open(md_file, "rb") as fh:
                            head = fh.read(4096).decode("utf-8", errors="replace")
                        fm, body = parse_frontmatter(head)
                        fm_title = frontmatter_value(fm, "title")
                        if fm_title:
                            title = fm_title
                        else:
                            for line in body.splitlines()[:10]:
                                if line.startswith("# "):
                                    title = line[2:].strip()
                                    break
                    except Exception:
                        pass
                    pages_list.append(
                        {
                            "title": title,
                            "relpath": rel,
                            "path": str(md_file),
                            "size": md_file.stat().st_size,
                        }
                    )

            if not book_content and pages_list:
                parts = []
                for p in pages_list:
                    p_path = Path(p["path"])
                    if p_path.exists():
                        parts.append(p_path.read_text(encoding="utf-8", errors="replace"))
                book_content = "\n\n---\n\n".join(parts)

            return {
                "success": True,
                "domain": domain,
                "title": domain,
                "content": book_content,
                "folder": str(doc_dir),
                "path": str(doc_dir),
                "pages": pages_list,
            }
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def _allowed_roots(self) -> list[Path]:
        """Roots that API-reachable file access is confined to.

        The library base is the default. App-produced export artifacts are
        added (as the exact produced file, never the whole user-supplied
        output directory) when the app writes them; config-file parents are
        included so the Settings "open config folder" action works for the
        project config too.
        """
        with self._state_lock:
            extra = list(self._extra_roots)
        roots: list[Path] = [Path(self._storage.base)]
        roots.extend(extra)
        return roots

    def _register_artifact(self, artifact: str | Path) -> None:
        """Register an exact export artifact (file) as an allowed root.

        Only the produced file — never its parent directory — is added, so a
        client-supplied ``custom_path`` can never widen ``read_file`` /
        ``open_file`` access to an arbitrary subtree.
        """
        try:
            resolved = Path(artifact).resolve()
        except OSError:
            return
        with self._state_lock:
            self._extra_roots.add(resolved)

    def _is_config_target(self, path_like: str, *, allow_parent: bool) -> bool:
        """Whether *path_like* is one of the app's config files (or its dir).

        Config lives outside the library (project config in the CWD), so the
        Settings "open config" action needs this narrow exception instead of
        widening `_allowed_roots()` to the whole working directory.
        """
        try:
            resolved = Path(path_like).expanduser().resolve()
        except (OSError, ValueError):
            return False
        try:
            from ..utils.config import config_search_paths

            for _label, config_path in config_search_paths():
                candidate = Path(config_path).expanduser().resolve()
                if resolved == candidate:
                    return True
                if allow_parent and resolved == candidate.parent:
                    return True
        except Exception:
            pass
        return False

    def _resolve_under(self, path_like: str, roots: list[Path] | None = None) -> Path | None:
        """Resolve *path_like* and return it only if it lands under one of *roots*.

        Returns None for anything else. Used to confine API-reachable file access
        to the docharvest library (or other caller-approved roots).
        """
        try:
            p = Path(path_like).expanduser().resolve()
        except (OSError, ValueError):
            return None
        if roots is None:
            roots = self._allowed_roots()
        for root in roots:
            try:
                p.relative_to(Path(root).resolve())
                return p
            except ValueError:
                continue
        return None

    def read_file(self, file_path: str) -> dict[str, Any]:
        """Read a single markdown page."""
        try:
            p = self._resolve_under(file_path)
            if p is None:
                return {"success": False, "error": "Path is outside the docharvest library"}
            if not p.exists() or not p.is_file():
                return {"success": False, "error": "File not found"}
            content = p.read_text(encoding="utf-8", errors="replace")
            return {"success": True, "content": content, "filename": p.name}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def delete_domain(self, domain: str) -> dict[str, Any]:
        """Delete a domain from the library and search index."""
        try:
            res = self._storage.delete_domain(domain)
            try:
                SearchIndex(base_dir=self._storage.base).delete_domain(domain)
            except Exception:
                pass
            return {"success": res}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def rename_domain(self, old_domain: str, new_domain: str) -> dict[str, Any]:
        """Rename a domain in the library and search index."""
        try:
            old_domain = (old_domain or "").strip()
            new_domain = (new_domain or "").strip()
            if not old_domain or not new_domain:
                return {"success": False, "error": "Domain name cannot be empty."}
            if old_domain == new_domain:
                return {"success": True, "domain": new_domain}

            res = self._storage.rename_domain(old_domain, new_domain)
            if not res:
                return {"success": False, "error": f"Could not rename '{old_domain}' to '{new_domain}'. Destination may already exist."}

            try:
                SearchIndex(base_dir=self._storage.base).rename_domain(old_domain, new_domain)
            except Exception:
                pass
            return {"success": True, "domain": new_domain}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def open_folder(self, target: str) -> dict[str, Any]:
        """Open a directory or highlight a file in Windows Explorer / Finder."""
        try:
            target = (target or "").strip()
            if not target:
                return {"success": False, "error": "Target is required"}

            if not Path(target).is_absolute():
                # Only a bare domain name is allowed as a relative input.
                if self._storage.domain_exists(target):
                    p = self._storage.domain_dir(target)
                else:
                    return {"success": False, "error": "Path is outside the docharvest library"}
            else:
                p = self._resolve_under(target)
                if p is None:
                    if self._is_config_target(target, allow_parent=True):
                        p = Path(target).expanduser().resolve()
                    else:
                        return {
                            "success": False,
                            "error": "Path is outside the docharvest library",
                        }

            if not p.exists():
                if p.parent.exists():
                    p = p.parent
                else:
                    p = Path(self._storage.base)

            if sys.platform == "win32":
                if p.is_file():
                    subprocess.Popen(["explorer.exe", f"/select,{p}"])
                else:
                    os.startfile(str(p))
            elif sys.platform == "darwin":
                if p.is_file():
                    subprocess.Popen(["open", "-R", str(p)])
                else:
                    subprocess.Popen(["open", str(p)])
            else:
                folder = p.parent if p.is_file() else p
                subprocess.Popen(["xdg-open", str(folder)])
            return {"success": True, "path": str(p)}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    # (open_local_folder alias removed in Phase 4 step 2: dead method,
    # never called from the TS surface, never typed in the frontend.)
    def open_file(self, target: str) -> dict[str, Any]:
        """Open a document / export file directly with the operating system's default application."""
        try:
            target = (target or "").strip()
            if not target:
                return {"success": False, "error": "Target is required"}
            if not Path(target).is_absolute():
                return {"success": False, "error": "Path is outside the docharvest library"}
            p = self._resolve_under(target)
            if p is None:
                if self._is_config_target(target, allow_parent=False):
                    p = Path(target).expanduser().resolve()
                else:
                    return {
                        "success": False,
                        "error": "Path is outside the docharvest library",
                    }
            if not p.exists():
                return {"success": False, "error": f"File not found: {p}"}

            if sys.platform == "win32":
                os.startfile(str(p))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(p)])
            else:
                subprocess.Popen(["xdg-open", str(p)])
            return {"success": True, "path": str(p)}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    # ── Search ───────────────────────────────────────────────────────────

    def search_docs(self, query: str, domain: str | None = None) -> list[dict[str, Any]]:
        """Run SQLite FTS5 search across all or a single domain."""
        query = (query or "").strip()
        if not query:
            return []
        try:
            hits = SearchIndex(base_dir=self._storage.base).search(
                query,
                domain=domain if domain and domain != "all" else None,
            )
            return [
                {
                    "domain": h["domain"],
                    "url": h["url"],
                    "title": h["title"],
                    "section_heading": h.get("section_heading", ""),
                    "snippet": h["snippet"],
                    "rank": round(abs(float(h.get("rank", 0.0))), 2),
                }
                for h in hits
            ]
        except Exception:
            return []

    # ── Snapshots & Diff ─────────────────────────────────────────────────

    def list_snapshots(self, domain: str) -> list[dict[str, Any]]:
        """List snapshot versions for *domain*."""
        try:
            meta = self._storage.get_metadata(domain)
            if not meta:
                return []
            snapshots = []
            for v in reversed(meta.get("versions") or []):
                snapshots.append(
                    {
                        "version_id": v.get("version", "?"),
                        "created_at": v.get("timestamp", ""),
                        "pages": int(v.get("pages", 0) or 0),
                        "size_bytes": int(v.get("size_kb", 0) or 0) * 1024,
                    }
                )
            return snapshots
        except Exception:
            return []

    def diff_snapshots(
        self, domain: str, old_version: str, new_version: str
    ) -> dict[str, Any]:
        """Compute diff between two snapshots via VersionManager (single source)."""
        try:
            from ..storage.versioning import VersionManager, VersioningError

            try:
                diff_text = VersionManager(self._storage).diff(
                    domain, old_version, new_version
                )
            except VersioningError as exc:
                # No fallback to the live docs.md: a missing version is an
                # error, not "whatever the library currently holds".
                return {"success": False, "error": str(exc)}

            diff_lines = diff_text.splitlines()
            added = sum(1 for l in diff_lines if l.startswith("+") and not l.startswith("+++"))
            removed = sum(1 for l in diff_lines if l.startswith("-") and not l.startswith("---"))
            has_changes = bool(diff_lines)

            return {
                "success": True,
                "domain": domain,
                "old_version": old_version,
                "new_version": new_version,
                "pages_added": 0,
                "pages_removed": 0,
                "pages_changed": 1 if has_changes else 0,
                "lines_added": added,
                "lines_removed": removed,
                "changes": [
                    {
                        "url": domain,
                        "status": "changed" if has_changes else "unchanged",
                        "lines_added": added,
                        "lines_removed": removed,
                        "diff_text": "\n".join(diff_lines[:300]),
                    }
                ] if has_changes else [],
            }
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def get_doc_graph(self, domain: str, query: str = "") -> dict[str, Any]:
        """Build and query the concept and entity graph for domain."""
        try:
            from ..search.graph import load_graph_cached
            doc_dir = self._storage.domain_dir(domain)
            pages_dir = doc_dir / "pages"
            if not pages_dir.exists():
                return {
                    "success": True,
                    "domain": domain,
                    "node_count": 0,
                    "edge_count": 0,
                    "nodes": [],
                    "edges": [],
                    "matches_count": 0,
                    "results": []
                }
            graph = load_graph_cached(domain, pages_dir)
            if query and query.strip():
                res = graph.query(query.strip(), limit=25)
                res["success"] = True
                return res

            nodes = [
                {
                    "id": n.id,
                    "label": n.label,
                    "type": n.node_type,
                    "file": n.file_path,
                    "snippet": n.snippet,
                }
                for n in list(graph.nodes.values())[:150]
            ]
            edges = [
                {
                    "source": e.source_id,
                    "target": e.target_id,
                    "relation": e.relation,
                }
                for e in graph.edges[:250]
                if e.source_id in graph.nodes and e.target_id in graph.nodes
            ]
            return {
                "success": True,
                "domain": domain,
                "node_count": len(graph.nodes),
                "edge_count": len(graph.edges),
                "nodes": nodes,
                "edges": edges,
                "matches_count": len(nodes),
                "results": [
                    {
                        "id": n.id,
                        "label": n.label,
                        "type": n.node_type,
                        "file": n.file_path,
                        "snippet": n.snippet,
                        "connected_entities": graph.get_neighbors(n.id, depth=1)[:6]
                    }
                    for n in list(graph.nodes.values())[:50]
                ]
            }
        except Exception as exc:
            return {"success": False, "error": str(exc), "nodes": [], "edges": [], "results": []}

    # ── Export Studio ────────────────────────────────────────────────────

    @staticmethod
    def _validate_export_dir(custom_path: str) -> Path | None:
        """Confine user-supplied export destinations away from traversal and OS dirs."""
        raw = str(custom_path or "").strip()
        if not raw or "\x00" in raw:
            return None
        if ".." in raw.replace("\\", "/").split("/"):
            return None
        try:
            resolved = Path(raw).expanduser().resolve()
        except (OSError, ValueError):
            return None
        if resolved == Path(resolved.anchor):
            return None

        protected: list[Path] = []
        if os.name == "nt":
            for env_key in (
                "SystemRoot",
                "WINDIR",
                "ProgramFiles",
                "ProgramFiles(x86)",
                "ProgramW6432",
                "ProgramData",
            ):
                val = os.environ.get(env_key)
                if val:
                    protected.append(Path(val))
            protected.extend(
                [
                    Path("C:/Windows"),
                    Path("C:/Program Files"),
                    Path("C:/Program Files (x86)"),
                    Path("C:/ProgramData"),
                ]
            )
        else:
            protected.extend(
                Path(p)
                for p in (
                    "/bin",
                    "/sbin",
                    "/usr",
                    "/etc",
                    "/lib",
                    "/lib64",
                    "/boot",
                    "/dev",
                    "/proc",
                    "/sys",
                    "/root",
                    "/run",
                    "/System",
                    "/Library",
                    "/Applications",
                    "/private/etc",
                    "/var/run",
                    "/var/log",
                    "/var/db",
                )
            )

        for sys_dir in protected:
            candidates = [sys_dir]
            try:
                candidates.append(sys_dir.resolve())
            except OSError:
                pass
            for candidate in candidates:
                if resolved == candidate or resolved.is_relative_to(candidate):
                    return None
        return resolved

    def export_doc(
        self, domain: str, format_type: str, custom_path: str | None = None
    ) -> dict[str, Any]:
        """Export documentation for *domain* to markdown bundle, PDF, or JSONL."""
        try:
            # Validate inputs BEFORE touching the filesystem: an invalid
            # domain or format must not create out_base or register roots.
            domain = (domain or "").strip()
            if not domain:
                return {"success": False, "error": "Domain is required"}

            fmt = (format_type or "").strip().lower()
            if fmt not in ("md", "pdf", "jsonl"):
                return {"success": False, "error": f"Unsupported format: {format_type}"}

            doc_dir = self._storage.domain_dir(domain)
            if not doc_dir.exists():
                return {"success": False, "error": f"Domain {domain} not found in library."}

            book_path = doc_dir / "docs.md"
            if not book_path.exists():
                book_path = doc_dir / "book.md"
            pages_dir = doc_dir / "pages"

            # Output base determination
            if custom_path:
                out_base = self._validate_export_dir(custom_path)
                if out_base is None:
                    return {
                        "success": False,
                        "error": "Export path is invalid or points to a protected system directory",
                    }
            else:
                cwd_str = str(Path.cwd()).lower()
                if "system32" in cwd_str or "syswow64" in cwd_str or "windows" in cwd_str:
                    out_base = Path.home() / "Downloads" / "docharvest-exports"
                else:
                    out_base = Path.cwd() / "exports"

            out_base.mkdir(parents=True, exist_ok=True)
            stem = domain_to_path_name(domain)

            if fmt == "md":
                dest = out_base / f"{stem}-book.md"
                if book_path.exists():
                    shutil.copy2(book_path, dest)
                elif pages_dir.exists():
                    # Build the bundle in the export destination only — never
                    # write docs.md back into the library as a side effect.
                    combined = [
                        p.read_text(encoding="utf-8", errors="replace")
                        for p in sorted(pages_dir.rglob("*.md"))
                    ]
                    if not combined:
                        return {"success": False, "error": "Source documentation pages not found to build markdown"}
                    dest.write_text("\n\n---\n\n".join(combined), encoding="utf-8")
                else:
                    return {"success": False, "error": "Source documentation pages not found to build markdown"}
                self._register_artifact(dest)
                return {"success": True, "path": str(dest), "format": "md"}

            elif fmt == "pdf":
                from docharvest.utils.export import export_to_pdf
                dest = out_base / f"{stem}-docs.pdf"
                if book_path.exists():
                    source_md = book_path
                elif pages_dir.exists():
                    import tempfile

                    combined = "\n\n---\n\n".join(
                        p.read_text(encoding="utf-8", errors="replace")
                        for p in sorted(pages_dir.rglob("*.md"))
                    )
                    if not combined.strip():
                        return {"success": False, "error": "No markdown content found to convert to PDF"}
                    handle = tempfile.NamedTemporaryFile(
                        "w", suffix=".md", delete=False, encoding="utf-8"
                    )
                    try:
                        handle.write(combined)
                        handle.close()
                        actual_path = export_to_pdf(handle.name, dest)
                    finally:
                        try:
                            Path(handle.name).unlink(missing_ok=True)
                        except OSError:
                            pass
                    self._register_artifact(actual_path)
                    return {"success": True, "path": str(actual_path), "format": "pdf"}
                else:
                    return {"success": False, "error": "No markdown content found to convert to PDF"}
                actual_path = export_to_pdf(source_md, dest)
                self._register_artifact(actual_path)
                return {"success": True, "path": str(actual_path), "format": "pdf"}

            elif fmt == "jsonl":
                from docharvest.utils.export import StoragePageSource, export_to_jsonl

                dest = out_base / f"{stem}-rag.jsonl"
                count = export_to_jsonl(
                    domain, StoragePageSource(self._storage, domain), str(dest)
                )
                if count == 0:
                    try:
                        dest.unlink(missing_ok=True)
                    except OSError:
                        pass
                    return {
                        "success": False,
                        "error": (
                            f"No page data for '{domain}'. The page tree is empty "
                            "(captured before granular storage). Re-capture the "
                            "domain to populate pages/, then export."
                        ),
                    }
                self._register_artifact(dest)
                return {
                    "success": True,
                    "path": str(dest),
                    "count": count,
                    "format": "jsonl",
                }
            else:  # pragma: no cover - guarded above
                return {"success": False, "error": f"Unsupported format: {format_type}"}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    # ── Diagnostics & Info ───────────────────────────────────────────────

    def get_diagnostics(self) -> dict[str, Any]:
        """Return details of the last crawl run."""
        with self._state_lock:
            return dict(self._last_run) if self._last_run else {}

    def get_system_info(self) -> dict[str, Any]:
        """Return app metadata."""
        return {
            "name": "DocHarvest",
            "version": __version__,
            "engine": f"DocHarvest Engine v{__version__} (AST + FastMCP v2 + fpdf2)",
            "author": "Rohan Shetty",
            "python": sys.version.split()[0],
            "platform": sys.platform,
            "library_dir": str(self._storage.base),
            "cwd": str(Path.cwd()),
        }

    def is_render_available(self) -> dict[str, Any]:
        """Check if Playwright headless browser rendering is installed and available."""
        try:
            from ..utils.renderer import is_render_available
            return {"available": is_render_available()}
        except Exception:
            return {"available": False}

    # ── Configuration ────────────────────────────────────────────────────

    def _config_snapshot(self) -> dict[str, Any]:
        """Resolved config values plus where they came from."""
        from ..utils.config import DEFAULTS, config_search_paths, load_full_config

        cfg = load_full_config()
        paths = [
            {"label": label, "path": str(path), "exists": path.is_file()}
            for label, path in config_search_paths()
        ]
        return {
            "values": cfg.values,
            "defaults": DEFAULTS,
            "presets": cfg.presets,
            "sources": cfg.sources,
            "paths": paths,
        }

    def get_config(self) -> dict[str, Any]:
        """Return the merged configuration the next capture would use."""
        try:
            snapshot = self._config_snapshot()
            return {"success": True, **snapshot}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def save_config(self, values: dict[str, Any], scope: str = "global") -> dict[str, Any]:
        """Persist *values* to the global or project config file.

        Only capture-related keys are accepted — the GUI must not be able to
        write arbitrary keys into a user's config file.
        """
        from ..utils.config import _CAPTURE_OPTION_KEYS, config_search_paths, save_config_values

        allowed = set(_CAPTURE_OPTION_KEYS) | {"retry_attempts", "min_content_chars"}
        if not isinstance(values, dict):
            return {"success": False, "error": "values must be an object"}

        unknown = sorted(set(values) - allowed)
        if unknown:
            return {"success": False, "error": f"Unsupported config keys: {', '.join(unknown)}"}

        targets = dict(config_search_paths())
        if scope not in targets:
            return {"success": False, "error": f"Unknown scope: {scope}"}

        try:
            written = save_config_values(values, path=targets[scope])
            snapshot = self._config_snapshot()
            return {"success": True, "path": written, **snapshot}
        except (ValueError, TypeError) as exc:
            return {"success": False, "error": str(exc)}
        except Exception as exc:
            return {"success": False, "error": str(exc)}
