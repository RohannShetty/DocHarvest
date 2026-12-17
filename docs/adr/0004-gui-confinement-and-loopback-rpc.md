# 0004 — GUI confinement and loopback RPC

- Status: Accepted
- Date: 2026-12-17

## Context

The React studio runs either inside a PyWebView desktop window (`gui/app.py`) or over a local HTTP and SSE companion server (`gui/server.py:GuiServer`). Both modes talk to `ApiBridge` (`gui/bridge.py`), which can read captured Markdown, export files, modify config files, and open OS folders.

Exposing `ApiBridge` over loopback HTTP introduces four risks:

- A foreign web page in the user's browser could call `POST /api/<method>` via cross-origin requests or DNS rebinding.
- Dynamic `getattr(bridge, method_name)` dispatch could reach private helpers, `cleanup()`, or future non-RPC methods.
- Unvalidated file paths or `custom_path` export targets could traverse out of `~/.docharvest/` or write into OS system directories.
- `HEAD /api/events` previously entered the blocking SSE stream, and capture worker threads must not call `window.evaluate_js()` or race `start_capture` / `cancel_capture` / `reset_capture` transitions.

## Decision

Confine both the loopback HTTP server (`gui/server.py`) and filesystem/thread operations (`gui/bridge.py`):

- **Host and Origin gate (`_request_allowed`):** `_host_allowed()` accepts only `_LOOPBACK_HOSTS` (`localhost`, `127.0.0.1`, `::1`) plus an explicit non-wildcard bind host on the bound port. `_origin_allowed()` rejects `"null"` opaque origins and allows only exact same-origin URLs, `_DEV_PROXY_ORIGINS` (`:5173`), or requests without an `Origin` header. `_send_cors()` echoes only exact allowed origins and allows `Content-Type, X-DocHarvest-Token`.
- **Method allowlist and token check (`do_POST`):** `POST /api/<method>` dispatches only against `_PUBLIC_API_METHODS` (22 explicit `ApiBridge` methods), caps request bodies at `_MAX_POST_BODY_BYTES` (1 MB) with bounded early-rejection draining (`_MAX_DRAIN_BYTES`, `_DRAIN_TIMEOUT_S`), and requires either an allowed `Origin` or a per-process `X-DocHarvest-Token` (`secrets.token_urlsafe(32)`) verified with `secrets.compare_digest()`.
- **SSE and HEAD confinement:** `do_HEAD` answers `/api/events` with headers only and never enters `_handle_sse()`. `_SHIM_SCRIPT` and `ApiBridge._drain_emit_queue()` allowlist JS callbacks strictly to `onCaptureProgress` and `onCaptureDone` (`_ALLOWED_JS_CALLBACKS`).
- **Filesystem confinement (`ApiBridge`):** `_resolve_under()` restricts `read_file()`, `open_folder()`, and `open_file()` to `self._storage.base`, exact registered export files (`_register_artifact()` adds the produced file only, never its parent directory), and explicit config paths (`_is_config_target()`). `_validate_export_dir()` rejects null bytes, `..` traversal, filesystem roots, and protected Windows/POSIX system directories before creating directories.
- **Thread synchronization:** `_capture_state_lock` serializes `start_capture()`, `cancel_capture()`, and `reset_capture()` so a live worker is never replaced or stripped of its `DomainLock`; `_state_lock` guards `_extra_roots`, `_last_run`, and `_event_listeners`.

## Consequences

- Foreign browser origins, DNS-rebinding hosts, and unauthenticated local callers cannot invoke bridge methods or read host files through `GuiServer`.
- `GuiServer` validates local headers rather than user credentials; it remains a single-user loopback companion and must not bind to `0.0.0.0` or be exposed publicly.
- Any new bridge RPC method requires explicit entry in `_PUBLIC_API_METHODS` in `gui/server.py`.
- Any new server-to-UI event name requires updating both `_ALLOWED_JS_CALLBACKS` in `gui/bridge.py` and the SSE filter in `gui/server.py:_SHIM_SCRIPT`.
