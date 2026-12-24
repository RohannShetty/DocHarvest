# Desktop and Browser GUI

DocHarvest provides the same capture and library interface in a native window or a local browser:

```bash
docharvest gui
docharvest gui --browser
docharvest gui --browser default --port 8765
```

## Capture workflow

1. Open the Capture workbench. Choose **Single URL** or **Batch queue**.
2. Enter the public URL in **Documentation URL**. Choose **Check source** to inspect source information.
3. Open **Advanced pipeline** to configure page limit, workers, timeout, path scope, exclusions and destination. Choose **Use saved defaults** to populate a new job. **Quick test · 20 pages** limits discovery; **No page limit** does not guarantee full coverage.
4. Start capture and review progress, counts and warnings. A partial run does not prove complete coverage.
5. Open the report or file only when the result contains a real path. **Open reader**, **History** and **Export** appear for applicable library output. Inspect source provenance in the reader. Local output uses `book.md`; library output uses `docs.md`.

## Batch, partial output and recovery

Jobs retain their original source and options while you navigate the app. Diagnostics keeps process-session history, not durable history across restart. Cancellation is cooperative: it does not forcibly terminate a Python worker or release a live lock.

A partial refresh preserves prior verified active output and stores incomplete results under `partials/<uuid>`. First partial output is labelled. Successful or nonzero partial captures attempt to write `capture-report.json`; zero-page failure, cancellation or a report-write failure may leave no artifact. Check warnings and actual paths.

**Retry** repeats the whole source with its original settings. Transient page retries are automatic and bounded; failed-only manual resume is unavailable. Eligible later library captures can revalidate unchanged content. CLI `--full-refresh` bypasses DocHarvest conditional reuse.

## Preferences and configuration

Open **Preferences** from the sidebar. The screen shows merged values, built-in defaults, configuration paths, and read-only preset tables.

Choose the destination before saving:

| Scope | Location | Precedence |
| --- | --- | --- |
| Global | `~/.docharvest/config.toml` | Overrides built-in defaults |
| Project | `./docharvest.toml`, relative to the GUI process working directory | Overrides global values |

Only supported capture-related keys can be saved. The writer retains unrelated tables, presets, and standalone comments; comments on a rewritten setting line may be replaced. **Reset to Defaults** changes the form only until you save it.

Saving preferences does not change a running job. Choose **Use saved defaults** in the workbench to apply them to a new job. CLI arguments override saved defaults.

## Local browser security

The browser companion exposes local file and capture operations. Keep its server bound to loopback. Host validation rejects unrelated hostnames, and origin checks reject foreign sites and opaque origins such as `Origin: null`. Explicit local development origins on port 5173 remain supported. Native clients without an Origin header are allowed: this is not authentication, a remote API, or protection from other local software.

Do not forward the GUI port to the internet, proxy untrusted sites through it, or treat it as a multi-user service.

## Development and debug tests

Run the backend on port 8765, then start Vite in another terminal:

```bash
docharvest gui --browser default --port 8765
cd frontend
npm ci
npm run dev
```

Vite proxies `/api` and `/api/events` to `127.0.0.1:8765`. A running backend is required for real capture operations.

```bash
# From the repository root
uv run pytest -q -p no:cacheprovider
uv run pytest tests/test_gui_server.py tests/test_gui_bridge.py tests/test_gui_bridge_safety.py tests/test_gui_config_bridge.py

# From frontend/; use Node 22.18+ or a newer compatible runtime
node --experimental-strip-types --test src/lib/__tests__/flow.test.mjs src/lib/__tests__/batch.test.mts
npm run typecheck
npm run lint
npm run build
```

`npm run build` refreshes the assets shipped in `src/docharvest/gui/web/`. A source-only change will not update an already-built desktop bundle until this command runs. Python tests and frontend unit tests cover logic and protocol behavior; they do not replace manual visual, keyboard, responsive, and real-capture acceptance tests.
