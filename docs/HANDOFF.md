# GitBook Downloader v9.0.1 Handoff & Architecture Memory

This document serves as the canonical handoff and knowledge-transfer record for **GitBook Downloader v9.0.1**. It outlines all architectural improvements, engine hardening mechanisms, UI overhaul decisions, known edge-cases, and instructions for continuing development.

> **Status note (2026-09-16).** This is a historical v9.0.1 record, kept for its architecture rationale — the paths and numbers in it describe that release, not the current tree. Verified current state:
>
> * **Version in this checkout:** `v11.8.0` (`pyproject.toml`, `src/docharvest/__init__.py`). [`CHANGELOG.md`](../CHANGELOG.md) — not this file — is the source of truth for what shipped. Current GUI usage and recovery are documented in [`GUI_GUIDE.md`](GUI_GUIDE.md).
> * **Test suite:** current counts and verification date are generated in [`lib/stats.ts`](lib/stats.ts). Regenerate with `node docs/scripts/sync-stats.mjs --run`; historical counts below do not describe the current release.
> * **Standalone executable:** `dist/docharvest.exe` (~79 MB), produced by `python build_exe.py`. The release workflow attaches it as `docharvest-windows-latest.exe`.
> * **GUI assets:** built from `frontend/` into `src/docharvest/gui/web/` (the `frontend/src/views/*.tsx` files named in §3 no longer exist; the shipped GUI is the `gui/web` bundle driven by `gui/bridge.py`).
> * **New since this handoff:** bundled agent skill + `docharvest skill install`, non-blocking MCP capture, per-page search anchors, recursive concept graph, single snapshot per capture, and Windows-safe `host:port` domains.

---

## 1. Executive Summary & Release Metadata

* **Version**: `9.0.1` (Bumped from `9.0.0`)
* **Git Tag**: `v9.0.1`
* **Target Branches**: `main` and `master` on `origin` (GitHub: `RohannShetty/DocHarvest`)
* **Standalone Executable**: `dist/gitbook-dl.exe` (32.9 MB, bundled with React 18 + Vite web assets)
* **Test Suite Status**: 484 Passed, 2 Skipped (optional `mcp` library tests), 0 Failures.

---

## 2. Codebase Audit & Engine Hardening Architecture

### A. Self-Recovering Domain Locks & Cross-Platform PID Validation
* **Source Location**: [`src/docharvest/storage/manager.py`](file:///D:/docharvest/src/docharvest/storage/manager.py)
* **Problem**: Aborted or interrupted crawling processes previously left `.lock` files in `~/.docharvest/locks/<domain>.lock`, permanently blocking subsequent runs with `LockHeldError` unless manually deleted.
* **Solution**:
  1. Implemented cross-platform process validation:
     * **Windows**: `ctypes.windll.kernel32.OpenProcess` and `GetExitCodeProcess` verifying `STILL_ACTIVE (259)`.
     * **POSIX**: `os.kill(pid, 0)` checking for `ESRCH`.
  2. `DomainLock._is_stale()` automatically detects if the process holding the lock has terminated, releasing the lock file immediately.
  3. Registered `atexit` cleanup handler `_cleanup_process_locks()` to guarantee that any locks acquired by the current Python runtime are cleaned up on clean or error exits.
  4. Added `StorageManager.list_active_locks()` and `StorageManager.clear_all_locks(force=True)`.

### B. Single-Page Application (SPA) Auto-Scoping & Fast Crawling
* **Source Location**: [`src/docharvest/engine.py`](file:///D:/docharvest/src/docharvest/engine.py)
* **Problem**: Sites like `https://pi.dev/docs/latest` (custom Next.js/React SPAs) lack `sitemap.xml` and `llms.txt`. When crawling without an explicit `--path-scope`, the BFS crawler discovered the navbar root (`/`) and wandered off into marketing pages (`/news`, `/models`, `/packages`), sequentially crawling hundreds of non-documentation pages.
* **Solution**:
  1. `_bfs_crawl` automatically checks if `path_scope` was provided. If not, and the starting URL has a subpath (e.g. `/docs/latest`), it bounds the BFS link extraction to `(start_path,)`.
  2. Real-time discovery progress callbacks (`phase: "discovered"`) are emitted during `_bfs_crawl` so the UI terminal and stats update in real time instead of remaining silent.
  3. **Benchmark**: `https://pi.dev/docs/latest` crawls and downloads all 30 pages in **18.39 seconds**.

### C. Cooperative Non-Blocking Cancellation
* **Source Locations**: [`src/docharvest/engine.py`](file:///D:/docharvest/src/docharvest/engine.py), [`src/docharvest/gui/bridge.py`](file:///D:/docharvest/src/docharvest/gui/bridge.py), [`src/docharvest/gui/app.py`](file:///D:/docharvest/src/docharvest/gui/app.py)
* **Problem**: Clicking "Cancel" or closing the window could leave background threads running as zombies.
* **Solution**:
  1. `stream_download` and `_bfs_crawl` accept `cancel_check: Callable[[], bool]`.
  2. `ThreadPoolExecutor` immediately invokes `executor.shutdown(wait=False, cancel_futures=True)` when cancellation is requested.
  3. PyWebView window closing event is connected to `bridge.cleanup()` in `app.py`.

### D. Socket Handshake Timeouts
* **Source Location**: [`src/docharvest/utils/retry.py`](file:///D:/docharvest/src/docharvest/utils/retry.py)
* **Solution**: `TimeoutHTTPAdapter` automatically injects `DEFAULT_CONNECT_TIMEOUT = 5.0s` and per-request read timeouts on all outgoing HTTP connections to prevent hung TCP handshakes.

---

## 3. UI Overhaul (Premium Shadcn & Motion)

### A. Design Contract & Tokens
* **Source Location**: [`frontend/src/index.css`](file:///D:/docharvest/frontend/src/index.css)
* **Features**:
  * Dark theme palette using clean zinc/slate tokens with subtle glassmorphic styling (`.glass-panel`, `.glass-card`).
  * Micro-interactions (`.interactive-scale`) with active press states and hover highlights.
  * Custom glowing indicators (`.glow-cyan`, `.glow-emerald`, `.glow-rose`).

### B. Capture Studio View
* **Source Location**: [`frontend/src/views/CaptureStudio.tsx`](file:///D:/docharvest/frontend/src/views/CaptureStudio.tsx)
* **Features**:
  * **Active Storage Lock Banner**: Real-time lock status badge displaying PID, domain, and age with an instant "Unlock & Force Reset" button.
  * **Action Controls**: High-contrast glowing "Start Capture", pulsing red "Cancel Capture", and dedicated "Force Reset" CTA.
  * **Telemetry Dashboard**: Animated radial SVG progress ring with pages/second speed and 4 live telemetry cards.
  * **Filterable Live Terminal**: Real-time search, log level filters (`All`, `Downloaded`, `Discovered`, `Errors`), one-click log copying, and clear terminal button.

### C. Supporting Views & Components
* **Document Library** ([`frontend/src/views/LibraryView.tsx`](file:///D:/docharvest/frontend/src/views/LibraryView.tsx)): Sorted grid by recent date, pages, size, or domain, with tailored provider badges.
* **Export Studio** ([`frontend/src/views/ExportView.tsx`](file:///D:/docharvest/frontend/src/views/ExportView.tsx)): Format cards for RAG JSONL vector datasets, PDF printable handbooks, and unified markdown (`book.md`).
* **Snapshot Diff Studio** ([`frontend/src/views/DiffView.tsx`](file:///D:/docharvest/frontend/src/views/DiffView.tsx)): Unified diff viewer with additions/removals counters.
* **Search Studio** ([`frontend/src/views/SearchView.tsx`](file:///D:/docharvest/frontend/src/views/SearchView.tsx)): SQLite FTS5 BM25 search with snippet previews and one-click "Read in Studio" modal.
* **Diagnostics** ([`frontend/src/views/DiagnosticsView.tsx`](file:///D:/docharvest/frontend/src/views/DiagnosticsView.tsx)): Real-time lock inspector and runtime environment telemetry.

---

## 4. How to Build & Test

### Running the Python Backend Tests
```powershell
pytest
```
*Expected output: the run is green (MCP ships as a base dependency, so nothing is skipped for it).
The authoritative, published count lives in `docs/lib/stats.ts` and is regenerated, not typed.*

### Building the Frontend Assets
```powershell
cd frontend
npm run build
```
*Outputs compiled assets into `src/docharvest/gui/web/`*

### Building the Standalone Executable
```powershell
python build_exe.py
```
*Outputs `dist/docharvest.exe` (~79 MB)*

### Launching the Desktop GUI
```powershell
.\dist\docharvest.exe --gui
# Or in development:
python -m docharvest.cli --gui
```
