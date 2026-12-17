# 0002 — `api.capture` owns every capture side effect

- Status: Accepted
- Date: 2026-12-01

## Context

A capture writes in several places: the library at `~/.docharvest/`, an optional
project-local directory, a snapshot taken before overwriting, the SQLite search
index, and the concept graph. `engine.py` used to do part of that itself.

Two owners of the same write produced a real defect: a re-capture emitted
duplicate snapshot files. It also meant answering "what wrote this file?"
crossed module boundaries, which is the kind of question a future agent answers
wrong from the code alone.

## Decision

`api.capture()` owns every side effect of a capture:

- it decides where output lands (`both` / `library` / `local`) and reports
  `library_path` / `local_path`;
- it takes the single snapshot, before the download starts;
- it publishes the page tree, book file and manifest, and indexes the result;
- it collects non-fatal problems as `warnings`, and raises `CaptureError` for
  failures.

`engine.py` fetches and extracts only. It does not snapshot, and it does not
decide output placement. Every UI — CLI, TUI, GUI, MCP — calls `api.capture()`,
and none imports the engine. A new documentation platform is added by
registering a provider, not by branching in the engine or the facade.

## Consequences

- Adding an output artifact is a change in `api.py` / `output_contract.py`, never
  in `engine.py`.
- One capture produces at most one snapshot. A byte-identical re-capture produces
  none, so re-capturing an unchanged site cannot inflate the version history.
- The TUI mirrors this contract in `tui/engine_protocol.py`. Changing `api.py`
  without updating that mirror breaks the TUI tests.
- A ticket saying "the output is wrong" is routed to the facade, not the crawler.
- The cost: the facade holds the orchestration and is the widest module to read.
  That is accepted, because one owner is cheaper than two.
