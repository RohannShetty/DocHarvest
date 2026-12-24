"""DocHarvest — Desktop GUI and CLI surface.

    docharvest                        → Desktop GUI (or TUI fallback)
    docharvest gui                    → Desktop GUI
    docharvest capture <url> [--scope P]... [--exclude P]... [--max-pages N]
                  [--workers N] [--latest-only] [--versions v1,v2]
                  [--output both|library|local] [-o DIR] [--no-snapshot]
                  [--preset NAME]                                     (alias: dl)
    docharvest <url>                  → sugar for capture
    docharvest search QUERY [-d DOMAIN] [-l N]
    docharvest ls                     → library domains (alias: list)
    docharvest history DOMAIN · diff DOMAIN V1 V2
    docharvest split FILE --max-mb X [-o DIR] [-q]
    docharvest config [init|show|path] · mcp · tui

All captures go through the facade (:func:`docharvest.api.capture`)
— this module owns no download logic.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from . import __version__
except ImportError:  # pragma: no cover - direct-script fallback
    __version__ = "11.9.0"


# ── Helpers ─────────────────────────────────────────────────────────────


def _configure_console_streams() -> None:
    """Ensure standard output and error streams handle Unicode without charmap crashes."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _looks_like_url(text: str) -> bool:
    return text.startswith("http://") or text.startswith("https://")


def _import_tui_run():
    """Lazy-import seam for the TUI entrypoint (patchable in tests).

    Kept separate from :func:`_launch_tui` so tests can simulate a missing
    'textual' install without intercepting builtins.__import__ (unreliable
    for relative imports) or booting the real Textual app.
    """
    try:
        from .tui import run as tui_run
        return tui_run
    except ImportError:
        from .tui.app import run as tui_run  # type: ignore[no-redef]
        return tui_run


def _launch_tui() -> int:
    """Launch the Textual TUI lazily; print a friendly message if missing."""
    try:
        tui_run = _import_tui_run()
    except ImportError:
        print("The interactive TUI isn't available in this installation.",
              file=sys.stderr)
        print("It needs the 'textual' package "
              "(pip install \"docharvest[tui]\").", file=sys.stderr)
        print("You can still use the CLI:  docharvest capture <url>",
              file=sys.stderr)
        return 1
    tui_run()
    return 0


def _launch_gui() -> int:
    """Launch the Desktop GUI; fall back to browser server or TUI if unavailable."""
    try:
        from .gui import launch_gui
        launch_gui()
        return 0
    except ImportError:
        try:
            from .gui.server import launch_browser_gui
            return launch_browser_gui(browser="default")
        except Exception:
            return _launch_tui()
    except Exception as exc:
        print(f"Note: Desktop GUI unavailable ({exc}). Starting browser GUI…", file=sys.stderr)
        try:
            from .gui.server import launch_browser_gui
            return launch_browser_gui(browser="default")
        except Exception:
            return _launch_tui()



def _banner(title: str, char: str = "─", width: int = 60) -> tuple[str, str, str]:
    """Return (top_rule, title_line, bottom_rule) for a section banner."""
    return (char * width, f"  {title}", char * width)

def _print_progress(event) -> None:
    """Render one facade ProgressEvent as a console line."""
    if event.kind == "discovered":
        print(f"  🔍 Discovered {event.count} pages...")
    elif event.kind == "downloaded":
        title = event.title or event.url or ""
        size = f" ({event.size_kb:.1f} KB)" if event.size_kb is not None else ""
        print(f"  ✅ {title}{size}")
    elif event.kind == "failed":
        print(f"  ❌ {event.url}: {event.message}", file=sys.stderr)
    # "written" is summarised by the result block below.


def _print_capture_result(result) -> None:
    width = 60
    print()
    print("─" * width)
    print(f"  Provider:      {result.provider}")
    print(f"  Pages:         {result.pages_captured}"
          f"   (skipped: {result.skipped})")
    if getattr(result, "partial", False):
        print(f"  Outcome:       PARTIAL ({getattr(result, 'pages_failed', 0)} failed)")
    if getattr(result, "pages_revalidated", 0):
        print(f"  Revalidated:   {result.pages_revalidated} unchanged")
    if getattr(result, "partial_path", None):
        print(f"  Partial:       {result.partial_path}")
    if getattr(result, "report_path", None):
        print(f"  Report:        {result.report_path}")
    if result.local_path:
        print(f"  Local output:  {result.local_path}")
    if result.library_path:
        print(f"  Library:       {result.library_path}")
    if result.book_file:
        print(f"  Book file:     {result.book_file}")
    if result.manifest_file:
        print(f"  Manifest:      {result.manifest_file}")
    for warning in result.warnings:
        print(f"  ⚠ {warning}", file=sys.stderr)
    print("─" * width)
    print()


# ── Commands ────────────────────────────────────────────────────────────


def cmd_capture(args) -> int:
    """Capture a documentation site via the facade."""
    from .api import LATEST_ONLY, CaptureError, _default_storage, capture
    from .utils.config import capture_options_from_config, load_full_config

    cfg = load_full_config()

    site_versions = None
    if getattr(args, "latest_only", False):
        site_versions = (LATEST_ONLY,)
    elif args.versions:
        site_versions = tuple(
            v.strip() for v in args.versions.split(",") if v.strip()
        )

    cli_overrides = {
        "workers": args.workers,
        "max_pages": args.max_pages,
        "path_scope": tuple(args.scope) if args.scope else None,
        "exclude_paths": tuple(args.exclude) if args.exclude else None,
        "site_versions": site_versions,
        "output_mode": args.output,
        "local_dir": str(args.output_dir) if args.output_dir else None,
        "snapshot": False if args.no_snapshot else None,
        # None when the flag is absent so `render = true` in config/presets
        # is preserved instead of being stomped by an implicit False.
        "render": getattr(args, "render", None),
        "full_refresh": getattr(args, "full_refresh", None),
    }

    try:
        options = capture_options_from_config(
            cfg, preset=args.preset, cli_overrides=cli_overrides
        )
    except KeyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if getattr(options, "render", False):
        from .utils.renderer import is_render_available

        if not is_render_available():
            print(
                'Error: --render requires Playwright. Install with: '
                'pip install "docharvest[render]" && playwright install chromium',
                file=sys.stderr,
            )
            return 2

    if args.max_pages is not None and args.max_pages <= 0:
        print("Error: --max-pages must be a positive number "
              "(omit it for unlimited).", file=sys.stderr)
        return 2

    urls = list(args.url or [])
    if getattr(args, "file", None):
        try:
            urls.extend(_read_url_file(args.file))
        except OSError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
    if not urls:
        preset_table = cfg.preset(args.preset or "")
        if not preset_table or not preset_table.get("url"):
            print("Error: a URL (or a --preset with a url) is required.",
                  file=sys.stderr)
            return 2
        urls = [str(preset_table["url"])]

    if len(urls) > 1:
        return _cmd_capture_batch(urls, options)

    target = urls[0]

    top, title, bottom = _banner(f"Capturing {target}", char="=", width=50)
    print()
    print(top)
    print(title)
    print(f"  Output mode: {options.output_mode}   Workers: {options.workers}")
    if options.max_pages:
        print(f"  Max pages:   {options.max_pages}")
    if getattr(options, "render", False):
        print("  JS Rendering: enabled (headless browser)")
    print(bottom)
    print()

    try:
        result = capture(target, options, progress=_print_progress)
    except CaptureError as exc:
        print(f"\nError: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n  Cancelled.")
        return 130

    _print_capture_result(result)

    # Post-capture exports if requested via flags. The destination root is
    # taken from the capture result, never from the CWD.
    if getattr(args, "rag", False) and result.pages_captured > 0:
        try:
            from .identity import canonical_domain
            from .storage import domain_to_path_name
            from .utils.export import StoragePageSource, export_to_jsonl

            storage = _default_storage()
            domain = canonical_domain(target)
            path_name = domain_to_path_name(domain)
            base_out = _export_root(result)
            exports_dir = base_out / "exports"
            if exports_dir.exists():
                rag_dest = exports_dir / f"{path_name}_rag.jsonl"
            else:
                rag_dest = base_out / f"{path_name}_rag.jsonl"
            rag_dest.parent.mkdir(parents=True, exist_ok=True)
            # Local-only captures leave the library untouched; read the page
            # tree the capture just wrote under result.local_path rather than
            # the empty library storage.
            if result.library_path is None and (result.local_path or getattr(result, "partial_path", None)):
                source = _LocalPageTree(Path(result.local_path or result.partial_path) / "pages")
            else:
                source = storage
            export_to_jsonl(domain, StoragePageSource(source, domain), str(rag_dest))
            if rag_dest.exists():
                print(f"  📄 RAG JSONL:   {rag_dest}")
            else:
                print(f"  ⚠ RAG export wrote no pages for {domain}.", file=sys.stderr)
        except Exception as exc:
            print(f"  ⚠ RAG export failed: {exc}", file=sys.stderr)

    if getattr(args, "pdf", False) and result.pages_captured > 0 and result.book_file:
        try:
            from .identity import canonical_domain
            from .storage import domain_to_path_name
            from .utils.export import export_to_pdf

            domain = canonical_domain(target)
            path_name = domain_to_path_name(domain)
            base_out = _export_root(result)
            exports_dir = base_out / "exports"
            if exports_dir.exists():
                pdf_dest = exports_dir / f"{path_name}_handbook.pdf"
            else:
                pdf_dest = base_out / f"{path_name}_handbook.pdf"
            pdf_dest.parent.mkdir(parents=True, exist_ok=True)
            export_to_pdf(result.book_file, pdf_dest)
            if pdf_dest.exists():
                print(f"  📑 PDF Book:    {pdf_dest}")
            else:
                print("  ⚠ PDF export wrote no file.", file=sys.stderr)
        except Exception as exc:
            print(f"  ⚠ PDF export failed: {exc}", file=sys.stderr)

    if result.pages_captured == 0 or getattr(result, "pages_failed", 0):
        return 1
    return 0


def _read_url_file(path: str) -> list[str]:
    """Read one URL per line, skipping blanks and ``#`` comments."""
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"URL file not found: {p}")
    urls: list[str] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        urls.append(line)
    return urls


def _cmd_capture_batch(urls: list[str], options) -> int:
    """Capture several URLs sequentially and print a per-item summary."""
    from .api import capture_many

    print(f"\nCapturing {len(urls)} site(s), one at a time...\n")
    result = capture_many(urls, options, progress=_print_progress)
    for item in result.items:
        if item.ok and item.result is not None:
            label = "PARTIAL" if getattr(item.result, "partial", False) else "OK"
            print(f"  {label}   {item.url}  ({item.result.pages_captured} pages)")
        else:
            print(f"  FAIL {item.url}  {item.error}", file=sys.stderr)
    suffix = " (batch aborted by cancel)" if result.cancelled else ""
    partial_count = getattr(result, "partial", 0)
    print(f"\n{result.succeeded - partial_count} complete, {partial_count} partial, {result.failed} failed{suffix}")
    incomplete = any(item.result and getattr(item.result, "pages_failed", 0) for item in result.items)
    return 0 if result.failed == 0 and not result.cancelled and not incomplete else 1


def _export_root(result) -> Path:
    """Return the output root a post-capture export should land in."""
    return Path(result.local_path or result.library_path or getattr(result, "partial_path", None) or Path.cwd())


class _LocalPageTree:
    """StorageManager-like view over a local ``pages/`` tree.

    A ``--output local`` capture never writes the library, so its pages live
    only under ``./<domain>-docs/pages``. This adapter lets
    :func:`export_to_jsonl` reuse :class:`StoragePageSource` against that
    directory instead of reading the (empty) library storage.
    """

    def __init__(self, pages_dir: Path) -> None:
        self._pages_dir = pages_dir

    def list_pages(self, domain: str) -> list[str]:
        if not self._pages_dir.is_dir():
            return []
        return sorted(
            p.relative_to(self._pages_dir).as_posix()
            for p in self._pages_dir.rglob("*.md")
            if p.is_file()
        )

    def load_page(self, domain: str, relpath: str) -> str | None:
        target = (self._pages_dir / relpath).resolve()
        try:
            target.relative_to(self._pages_dir.resolve())
        except ValueError:
            return None
        return target.read_text(encoding="utf-8") if target.is_file() else None


def cmd_search(args) -> int:
    """Search downloaded documentation."""
    from .identity import canonical_domain
    from .search import SearchIndex

    search = SearchIndex()
    domain = canonical_domain(args.domain) if args.domain else None
    results = search.search(args.query, domain=domain, limit=args.limit)

    if not results:
        print(f"No results found for '{args.query}'.")
        return 0

    _top, _title, _bottom = _banner(f"Search results for: {args.query}")
    print(f"\n{_top}")
    print(_title)
    print(f"{_bottom}\n")

    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['title']}")
        print(f"     Domain: {r['domain']}")
        print(f"     URL:    {r['url']}")
        print(f"     Score:  {r.get('rank', 0):.2f}")
        print()

    _top, _title, _bottom = _banner(f"{len(results)} result(s)")
    print(_top)
    print(_title)
    print(f"{_bottom}\n")
    return 0


def cmd_list(args) -> int:
    """List library domains."""
    from .storage import StorageManager

    storage = StorageManager()
    domains = storage.list_domains()

    if not domains:
        print("No domains captured yet. Try: docharvest capture <url>")
        return 0

    _top, _title, _bottom = _banner(f"Library Domains ({len(domains)} total)")
    print(f"\n{_top}")
    print(_title)
    print(f"{_bottom}\n")

    for meta in domains:
        print(f"  📚 {meta.get('domain', '?')}")
        print(f"     Pages: {meta.get('total_pages', '?')}  "
              f"Provider: {meta.get('provider') or '?'}")
        print(f"     Last updated: {meta.get('last_scraped', '?')}")
        print()
    return 0


def cmd_history(args) -> int:
    """Show snapshot history for one domain."""
    from .identity import canonical_domain
    from .storage import StorageManager, VersionManager

    storage = StorageManager()
    versioning = VersionManager(storage)
    domain = canonical_domain(args.domain)

    if not storage.domain_exists(domain):
        print(f"Domain '{domain}' not found in the library.", file=sys.stderr)
        return 1

    meta = storage.get_metadata(domain) or {}
    versions = versioning.get_versions(domain)

    _top, _title, _bottom = _banner(f"History: {domain}")
    print(f"\n{_top}")
    print(_title)
    print(f"{_bottom}\n")
    print(f"  Provider: {meta.get('provider') or '?'}   "
          f"Pages: {meta.get('total_pages', '?')}")
    print(f"  Latest:   {meta.get('latest_version', '?')}\n")

    if not versions:
        print("  No snapshots recorded.")
    else:
        for v in versions:
            marker = " ← latest" if v.get("is_latest") else ""
            print(f"  🕑 {v.get('version')}  {v.get('timestamp', '')}"
                  f"  ({v.get('size_kb', 0)} KB){marker}")
    print()
    return 0


def cmd_diff(args) -> int:
    """Diff two snapshots of a domain."""
    from .identity import canonical_domain
    from .storage import StorageManager, VersionManager, VersioningError

    storage = StorageManager()
    versioning = VersionManager(storage)
    domain = canonical_domain(args.domain)

    if not storage.domain_exists(domain):
        print(f"Domain '{domain}' not found in storage.", file=sys.stderr)
        return 1

    try:
        diff_text = versioning.diff(domain, args.v1, args.v2)
    except VersioningError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not diff_text:
        print(f"No differences found between {args.v1} and {args.v2}.")
        return 0

    added = [l for l in diff_text.splitlines()
             if l.startswith("+") and not l.startswith("+++")]
    removed = [l for l in diff_text.splitlines()
               if l.startswith("-") and not l.startswith("---")]

    _top, _title, _bottom = _banner(f"Diff: {args.domain}  {args.v1} vs {args.v2}")
    print(f"\n{_top}")
    print(_title)
    print(f"{_bottom}\n")
    print(f"  Lines added:   {len(added)}")
    print(f"  Lines removed: {len(removed)}\n")

    if args.verbose:
        for line in diff_text.splitlines()[:200]:
            print(f"  {line}")
        print()
    return 0


def cmd_split(args) -> int:
    """Split a markdown file into chunks."""
    from .splitter import split_file

    try:
        if args.output_dir:
            Path(args.output_dir).mkdir(parents=True, exist_ok=True)

        results = split_file(
            input_path=str(args.file),
            output_dir=args.output_dir,
            max_mb=args.max_mb,
            quiet=args.quiet,
        )
        print(f"\n  ✅ Split into {len(results)} chunk(s)")
        for filename, size in results:
            print(f"     {filename} ({size / 1024:.1f} KB)")
        print()
        return 0
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def cmd_config(args) -> int:
    """Config subcommands: init | show | path."""
    from .utils.config import (
        capture_options_from_config,
        config_search_paths,
        find_config_files,
        init_default_config,
        load_full_config,
    )

    action = args.config_command or "show"

    if action == "init":
        dest = "./docharvest.toml" if args.project else None
        written = init_default_config(dest)
        print(f"Config ready: {written}")
        if not args.project:
            print("(Project-level file: docharvest config init --project)")
        return 0

    if action == "path":
        existing = dict(find_config_files())
        print("\nConfig search order (low → high precedence):")
        for label, path in config_search_paths():
            mark = "✓" if label in existing else "·"
            print(f"  [{mark}] {label:7} {path}")
        print()
        return 0

    # show (default)
    cfg = load_full_config()
    _top, _title, _bottom = _banner("Configuration")
    print(f"\n{_top}")
    print(_title)
    if cfg.sources:
        print(f"  Sources: {', '.join(cfg.sources)}")
    else:
        print("  Sources: (none found — using built-in defaults)")
    print(f"{_bottom}\n")
    for key in sorted(cfg.values):
        print(f"  {key}: {cfg.values[key]}")
    if cfg.presets:
        print("\n  Presets:")
        for name, table in sorted(cfg.presets.items()):
            desc = table.get("url", "(no url)")
            print(f"    • {name}  →  {desc}")
    else:
        print("\n  Presets: (none defined)")
    print()

    # Sanity-check that the config still builds valid capture options.
    try:
        capture_options_from_config(cfg)
    except Exception as exc:  # noqa: BLE001
        print(f"  ⚠ Config does not produce valid capture options: {exc}",
              file=sys.stderr)
        return 1
    return 0


def cmd_init(args) -> int:
    """Install the DocHarvest MCP server or read the compatibility catalog."""
    if getattr(args, "catalog", False):
        if getattr(args, "path", None) is not None or args.force or args.url or args.dry_run:
            print("Error: --catalog is a standalone read-only mode.", file=sys.stderr)
            return 2
        import json

        from .compatibility import load_registry

        print(json.dumps(load_registry(), indent=2, ensure_ascii=False))
        return 0

    from .installers import (
        InstallError,
        ServerSpec,
        apply,
        build_deeplink,
        get_client,
        plan,
        render_config,
    )

    try:
        client = get_client(args.client)
        spec = ServerSpec(
            command="docharvest",
            args=("mcp",),
            url=args.url,
        )
        if spec.remote and not client.supports_remote:
            raise ValueError(f"{client.name} does not support remote MCP registrations")

        if client.family in {"deeplink", "command", "manual"}:
            if getattr(args, "path", None) is not None:
                raise ValueError("This client uses a native setup recipe, not a configuration writer")
            if client.family == "deeplink":
                print(build_deeplink(client.deeplink_host or client.name, spec))
            else:
                print("Manual setup only; no commands executed or files written.")
                print(client.command_hint or "Run: docharvest mcp")
            return 0

        prepared = plan(
            client.name,
            path=getattr(args, "path", None),
            force=args.force,
            workspace=True,
            spec=spec,
        )
        if args.dry_run:
            print(f"{'Would write' if prepared.changed else 'Already configured'}: {prepared.path}")
            if spec.remote:
                print("Remote URL registration (URL omitted from preview).")
            else:
                print(render_config(client, ServerSpec()), end="")
            print("Preview shows only the new registration; existing settings are omitted.")
            return 0
        apply(prepared)
        print(f"{'Installed' if prepared.changed else 'Already configured'} DocHarvest MCP config for {client.name}: {prepared.path}")
        print("Server command: docharvest mcp")
        return 0
    except (InstallError, OSError, ValueError) as exc:
        print(f"Cannot install MCP config: {exc}", file=sys.stderr)
        return 1


def cmd_agent_init(args) -> int:
    """User-level MCP install (``docharvest setup``).

    Dry-run by default; ``--apply`` writes. ``docharvest init`` installs into
    a project/workspace path with write-by-default semantics, while ``setup``
    resolves the client's OS-specific user-level config file.
    """
    from .installers import InstallError, ServerSpec, apply, detect, get_client, plan, render_config

    if args.client == "auto":
        for client, path in detect().items():
            print(f"{client}: {path or 'not found'}")
        print("Detection is report-only; pass --client <name> to install.")
        return 0

    if getattr(args, "apply", False) and getattr(args, "dry_run", False):
        print("Error: --apply and --dry-run are mutually exclusive.", file=sys.stderr)
        return 2

    try:
        prepared = plan(args.client, path=args.path, force=args.force)
    except (InstallError, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not getattr(args, "apply", False):
        print(f"{'Would write' if prepared.changed else 'Already configured'}: {prepared.path}")
        print(render_config(get_client(prepared.client), ServerSpec()), end="")
        print("Preview shows only the new registration; existing settings are omitted.")
        print("\nDry run: nothing written. Re-run with --apply to write.")
        return 0

    try:
        apply(prepared)
    except (InstallError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"{'Installed' if prepared.changed else 'Already configured'} DocHarvest MCP config for {prepared.client}: {prepared.path}")
    print("Server command: docharvest mcp")
    return 0


def cmd_skill(args) -> int:
    """Bundled agent skills: list | install.

    Skills are shipped inside the package, so ``install`` works for any
    harness directory layout (`--output`) without the repo having to commit
    a copy per harness.
    """
    from .skills import SKILLS_DIR, available_skills, install_skill, skill_file

    action = getattr(args, "skill_command", None) or "list"

    if action == "install":
        names = available_skills()
        if not names:
            print("No bundled skills found; the installation looks incomplete.", file=sys.stderr)
            return 1
        name = getattr(args, "name", None) or (names[0] if len(names) == 1 else None)
        if name is None:
            print(
                f"Multiple skills bundled ({', '.join(names)}); name one: "
                f"docharvest skill install <name>",
                file=sys.stderr,
            )
            return 1
        target = Path(getattr(args, "output", None) or ".agents/skills")
        force = bool(getattr(args, "force", False))
        destination = target.expanduser() / name / "SKILL.md"
        existed = destination.exists()
        try:
            written = install_skill(name, target, force=force)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if existed and not force:
            print(f"Already installed (left unchanged): {written}")
            print("Pass --force to overwrite it.")
        else:
            print(f"Installed: {written}")
        return 0

    # list (default)
    names = available_skills()
    if not names:
        print("No bundled skills found; the installation looks incomplete.", file=sys.stderr)
        return 1
    print(f"Bundled skills ({SKILLS_DIR}):")
    for skill_name in names:
        print(f"  • {skill_name}  →  {skill_file(skill_name)}")
    print("\nInstall into a harness directory:")
    print("  docharvest skill install docharvest -o .claude/skills")
    return 0


def cmd_mcp(args) -> int:
    """Start the MCP server for AI assistant integration."""
    try:
        from .mcp import main as mcp_main
    except Exception:
        # A missing 'mcp' SDK surfaces as ImportError from the package import,
        # but a broken install surfaces as TypeError from server.py's module
        # level `FastMCP(...)` fallback ('NoneType' object is not callable);
        # the CLI must degrade to the friendly message either way.
        print("MCP functionality requires the 'mcp' package.", file=sys.stderr)
        print("Install it with: pip install docharvest[mcp]", file=sys.stderr)
        return 1
    profile = getattr(args, "profile", "full")
    # The `full` (12-tool) surface is the default advertised by server.json
    # (toolCount 12), SKILL.md, and installers.py; only non-default profiles
    # need to be forwarded explicitly.
    if profile == "full":
        mcp_main()
    else:
        mcp_main(profile=profile)
    return 0

def cmd_bench(args) -> int:
    """Run the checked-in network-free retrieval benchmark."""
    if getattr(args, "dataset", "fixtures") != "fixtures":
        print("Only the local 'fixtures' dataset is available.", file=sys.stderr)
        return 2
    try:
        from docharvest.benchmark import report_json, run_fixture

        serialized = report_json(run_fixture(getattr(args, "k", 5)))
    except Exception as exc:  # noqa: BLE001
        print(f"Benchmark failed: {exc}", file=sys.stderr)
        return 1
    print(serialized, end="")
    output = getattr(args, "json_path", None)
    if output:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(serialized, encoding="utf-8")
    return 0


def cmd_gui(args) -> int:
    """Launch the Desktop GUI or open in a web browser."""
    browser = getattr(args, "browser", None)
    port = getattr(args, "port", 0)
    if browser:
        try:
            from .gui.server import launch_browser_gui
            return launch_browser_gui(browser=browser, port=port)
        except Exception as exc:
            print(f"Error launching browser GUI: {exc}", file=sys.stderr)
            return 1
    return _launch_gui()


def cmd_tui(args) -> int:
    """Launch the interactive TUI."""
    return _launch_tui()


# ── Parser ──────────────────────────────────────────────────────────────


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docharvest",
        description=(
            "Capture documentation sites as Markdown — page tree, book file, "
            "and llms.txt manifest — into your project and a searchable library."
        ),
    )
    parser.add_argument(
        "--version", action="version",
        version=f"DocHarvest {__version__} (package: docharvest)",
    )
    sub = parser.add_subparsers(dest="command", help="Available commands")

    # capture (aliases: dl, crawl)
    cap = sub.add_parser(
        "capture", aliases=["dl", "crawl"],
        help="Capture a documentation site (URL or --preset name)",
    )
    cap.add_argument("url", nargs="*", default=None,
                     help="URL(s) of the documentation site (or omit with --preset)")
    cap.add_argument("--file", default=None, metavar="PATH",
                     help="Read URLs from a file (one per line; # comments skipped)")
    cap.add_argument("--scope", action="append", metavar="P",
                     help="Only pages under this URL path prefix (repeatable)")
    cap.add_argument("--exclude", action="append", metavar="P",
                     help="Skip URLs matching this path pattern (repeatable)")
    cap.add_argument("--max-pages", type=int, default=None, metavar="N",
                     help="Stop after N pages (default: unlimited)")
    cap.add_argument("--workers", type=int, default=None, metavar="N",
                     help="Parallel fetches (default: 8)")
    cap.add_argument("--latest-only", action="store_true",
                     help="Capture only the newest detected site version")
    cap.add_argument("--versions", metavar="V1,V2",
                     help="Comma-separated site versions to capture (default: all)")
    cap.add_argument("--output", choices=["both", "library", "local"],
                     default=None,
                     help="Where to write output (default: both)")
    cap.add_argument("-o", "--output-dir", default=None, metavar="DIR",
                     help="Project-local output directory "
                          "(default: ./<domain>-docs/)")
    cap.add_argument("--no-snapshot", action="store_true",
                     help="Don't snapshot the previous capture before overwriting")
    cap.add_argument("--preset", default=None, metavar="NAME",
                     help="Use a named [presets.<name>] entry from config")
    cap.add_argument("--full-refresh", action="store_true", default=None,
                     help="Fetch all pages again; skip conditional revalidation")
    cap.add_argument("--render", action="store_true", default=None,
                     help="Render JavaScript with headless browser (requires 'docharvest[render]')")
    cap.add_argument("--rag", action="store_true", default=False,
                     help="Export vector RAG JSONL dataset after capture")
    cap.add_argument("--pdf", action="store_true", default=False,
                     help="Export styled PDF handbook after capture")
    cap.set_defaults(func=cmd_capture)

    # setup: one-command MCP install (JSON family; dry-run by default).
    # NOTE: `init` already exists above with write-by-default semantics; this
    # spike deliberately uses a new name instead of changing that contract.
    initp = sub.add_parser(
        "setup",
        help="Install the DocHarvest MCP server into a client (dry-run by default)",
    )
    initp.add_argument(
        "--client",
        required=True,
        help="Client id: claude-code, claude-desktop, cursor, vscode, windsurf, or auto",
    )
    initp.add_argument("--apply", action="store_true",
                       help="Write the configuration (default is a dry run)")
    initp.add_argument("--dry-run", action="store_true",
                       help="Preview the new registration without exposing existing settings (default)")
    initp.add_argument("--force", action="store_true",
                       help="Replace an existing docharvest entry")
    initp.add_argument("--path", default=None, metavar="PATH",
                       help="Override the configuration path (advanced/testing)")
    initp.set_defaults(func=cmd_agent_init)

    # search
    srch = sub.add_parser("search", help="Search captured documentation")
    srch.add_argument("query", help="Search query (FTS5 syntax)")
    srch.add_argument("-d", "--domain", help="Restrict search to a domain")
    srch.add_argument("-l", "--limit", type=int, default=10,
                      help="Max results")
    srch.set_defaults(func=cmd_search)

    # ls (alias: list)
    lp = sub.add_parser("ls", aliases=["list"],
                        help="List library domains")
    lp.set_defaults(func=cmd_list)

    # history
    hp = sub.add_parser("history", help="Show snapshot history for a domain")
    hp.add_argument("domain", help="Domain name (e.g. docs.example.com)")
    hp.set_defaults(func=cmd_history)

    # diff
    dp = sub.add_parser("diff", help="Diff two snapshots of a domain")
    dp.add_argument("domain", help="Domain name")
    dp.add_argument("v1", help="First version identifier")
    dp.add_argument("v2", help="Second version identifier")
    dp.add_argument("-v", "--verbose", action="store_true",
                    help="Show the full diff")
    dp.set_defaults(func=cmd_diff)

    # split
    spl = sub.add_parser("split", help="Split a markdown file into chunks")
    spl.add_argument("file", help="Path to the markdown file")
    spl.add_argument("-o", "--output-dir", help="Output directory")
    spl.add_argument("--max-mb", "-s", type=float, default=1.0,
                     help="Max MB per chunk")
    spl.add_argument("-q", "--quiet", action="store_true",
                     help="Suppress progress output")
    spl.set_defaults(func=cmd_split)

    # config
    cp = sub.add_parser("config", help="Manage configuration")
    cp.add_argument("config_command", nargs="?", default=None,
                    choices=["init", "show", "path"])
    cp.add_argument("--project", action="store_true",
                     help="(with init) write ./docharvest.toml instead "
                          "of the global config")
    cp.set_defaults(func=cmd_config)

    # init
    ip = sub.add_parser(
        "init",
        help="Install the DocHarvest MCP server into a client",
    )
    init_mode = ip.add_mutually_exclusive_group(required=True)
    init_mode.add_argument("--client", help="Client id (for example: cursor, vscode, codex)")
    init_mode.add_argument("--catalog", action="store_true",
                           help="Print the packaged compatibility catalog as JSON; no configuration access")
    ip.add_argument(
        "--url",
        default=None,
        help="Use a remote MCP URL instead of the local `docharvest mcp` command",
    )
    ip.add_argument("--dry-run", action="store_true", help="Preview the new registration without exposing existing settings")
    ip.add_argument("--path", default=None, metavar="PATH",
                    help="Override the configuration path (advanced/testing)")
    ip.add_argument("--force", action="store_true", help="Replace an existing DocHarvest registration")
    ip.set_defaults(func=cmd_init)

    # benchmark
    bp = sub.add_parser("bench", help="Run the local network-free retrieval benchmark")
    bp.add_argument("--dataset", choices=("fixtures",), default="fixtures")
    bp.add_argument("--k", type=int, default=5, help="Results per query (default: 5)")
    bp.add_argument("--json", dest="json_path", metavar="PATH", help="Also write JSON output to PATH")
    bp.set_defaults(func=cmd_bench)

    # mcp
    mp = sub.add_parser("mcp", help="Start MCP server for AI assistants")
    mp.add_argument(
        "--profile",
        choices=("minimal", "full"),
        default="full",
        help="Tool schema profile (default: full — every tool; use minimal for core retrieval only)",
    )
    mp.set_defaults(func=cmd_mcp)

    sk = sub.add_parser("skill", help="List or install bundled agent skills")
    sk_sub = sk.add_subparsers(dest="skill_command", help="Skill actions")
    sk_list = sk_sub.add_parser("list", help="List bundled skills (default)")
    sk_list.set_defaults(func=cmd_skill)
    sk_inst = sk_sub.add_parser("install", help="Install a bundled skill into a harness directory")
    sk_inst.add_argument("name", nargs="?", help="Skill name (defaults to the only bundled skill)")
    sk_inst.add_argument(
        "-o", "--output", metavar="DIR",
        help="Harness skills root to install into (default: .agents/skills)",
    )
    sk_inst.add_argument("--force", action="store_true", help="Overwrite an existing skill file")
    sk_inst.set_defaults(func=cmd_skill)
    sk.set_defaults(func=cmd_skill)

    # gui
    gp = sub.add_parser("gui", help="Launch the Desktop GUI application or web browser interface")
    gp.add_argument(
        "--browser", "-b", nargs="?", const="default", default=None,
        help="Open the GUI in a web browser (e.g. 'zen', 'chrome', or default)",
    )
    gp.add_argument(
        "--port", "-p", type=int, default=0,
        help="Port to serve the GUI on when using --browser (default: random free port)",
    )
    gp.set_defaults(func=cmd_gui)

    # tui
    tp = sub.add_parser("tui", help="Launch the interactive TUI")
    tp.set_defaults(func=cmd_tui)

    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_console_streams()
    argv = list(sys.argv[1:] if argv is None else argv)

    # Bare invocation → Desktop GUI (or TUI fallback)
    if not argv:
        return _launch_gui()

    # Route top-level flags directly to corresponding commands
    first = argv[0].lower()
    if first in ("--gui", "-gui"):
        argv[0] = "gui"
    elif first in ("--mcp", "-mcp"):
        # Rewrite to the `mcp` subcommand so --profile (and any future
        # flags) are parsed exactly like `docharvest mcp --profile ...`,
        # instead of silently dropping everything after --mcp.
        argv[0] = "mcp"
    elif first in ("--tui", "-tui"):
        return _launch_tui()

    # Bare-URL sugar: `docharvest https://…` == `docharvest capture https://…`
    if _looks_like_url(argv[0]):
        argv.insert(0, "capture")

    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:  # pragma: no cover - argparse handles this
        parser.print_help()
        return 1

    return int(args.func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
