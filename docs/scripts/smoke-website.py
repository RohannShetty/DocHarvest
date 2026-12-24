#!/usr/bin/env python3
"""Exercise the actual static website export in a local browser.

Requires the project's optional Playwright render extra and an available browser.
Examples (after npm run build in docs/):
    python docs/scripts/smoke-website.py --output /tmp/docharvest-site-smoke
    python docs/scripts/smoke-website.py --base-path /DocHarvest --channel msedge --output C:/Temp/dh-site-smoke

The server binds to loopback only; no live crawl or external link is opened.
Failures are terminal and retain the screenshots/JSON evidence written so far.
"""
from __future__ import annotations

import argparse
import functools
import json
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

DOCS = Path(__file__).resolve().parents[1]
ROUTES = (
    "/", "/compatibility/", "/platforms/", "/mcp/", "/outputs/", "/compare/",
    "/integrations/codex/", "/integrations/kilocode/", "/integrations/opencode/",
)
WIDTHS = (360, 768, 1366)


class QuietHandler(SimpleHTTPRequestHandler):
    """Serve the static export under its optional Pages base path."""

    def __init__(self, *args, directory: str, base_path: str, **kwargs):
        self.base_path = base_path
        super().__init__(*args, directory=directory, **kwargs)

    def translate_path(self, path: str) -> str:
        pathname = urlsplit(path).path
        if self.base_path:
            if pathname == self.base_path:
                pathname = "/"
            elif pathname.startswith(self.base_path + "/"):
                pathname = pathname[len(self.base_path):]
            else:
                return str(Path(self.directory) / "__not_found__")
        return super().translate_path(pathname)

    def log_message(self, *args) -> None:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DOCS / "out")
    parser.add_argument("--base-path", default="")
    parser.add_argument("--channel", help="Available browser channel, e.g. msedge.")
    parser.add_argument("--executable-path", type=Path, help="Explicit existing browser binary.")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    base = args.base_path.rstrip("/")
    if base and (not base.startswith("/") or "//" in base or ".." in base):
        parser.error("Use a single URL path, e.g. /DocHarvest.")
    if args.channel and args.executable_path:
        parser.error("Choose a channel or executable path, not both.")
    if not (args.directory / "index.html").is_file():
        parser.error("Build the website first (npm run build in docs/).")
    for legacy in ("capture_studio.png", "document_library.png"):
        assert not (args.directory / "assets" / legacy).exists(), f"Legacy screenshot still exported: {legacy}"
    if args.output.exists():
        parser.error("Use a fresh output directory; do not overwrite earlier evidence.")
    args.output.mkdir(parents=True, exist_ok=False)
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        functools.partial(QuietHandler, directory=str(args.directory), base_path=base),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    root = origin + base

    evidence: dict = {"base_path": base, "status": "failed", "pages": []}
    failures: list[str] = []
    try:
        with sync_playwright() as pw:
            launch = {"headless": True, "chromium_sandbox": True}
            if args.channel:
                launch["channel"] = args.channel
            if args.executable_path:
                launch["executable_path"] = str(args.executable_path.resolve(strict=True))
            with pw.chromium.launch(**launch) as browser:
                evidence["browser_version"] = browser.version
                for width in WIDTHS:
                    context = browser.new_context(
                        viewport={"width": width, "height": 900},
                        reduced_motion="reduce",
                        service_workers="block",
                    )
                    # The showcase is entirely static. A request outside the local
                    # origin is a failed offline-acceptance check, not a network probe.
                    def offline_only(route):
                        if route.request.url.startswith(origin + "/"):
                            route.continue_()
                        elif route.request.url.startswith(("data:", "blob:")):
                            route.continue_()
                        else:
                            failures.append(f"external request: {urlsplit(route.request.url).hostname}")
                            route.abort()

                    context.route("**/*", offline_only)

                    # The static website requires no WebSocket connections.
                    def block_websocket(route):
                        failures.append(f"websocket request: {urlsplit(route.url).hostname}")
                        route.close()

                    context.route_web_socket("**/*", block_websocket)
                    page = context.new_page()
                    page.on("pageerror", lambda error: failures.append(f"pageerror: {error}"))
                    page.on("response", lambda response: failures.append(f"HTTP {response.status}: {urlsplit(response.url).path}") if response.status >= 400 else None)
                    for route in ROUTES:
                        response = page.goto(root + route, wait_until="networkidle", timeout=15000)
                        assert response and response.ok, f"Navigation failed: {width} {route}"
                        page.evaluate("document.fonts.ready")
                        logo = page.locator("header img[src$='/assets/logo.svg']")
                        expect(logo).to_have_attribute("src", f"{base}/assets/logo.svg")
                        page.wait_for_function(
                            "(img) => img.complete && img.naturalWidth > 0",
                            arg=logo.element_handle(),
                        )
                        links = page.locator("a[href^='/']").evaluate_all(
                            "(anchors) => anchors.map(a => a.getAttribute('href'))",
                        )
                        if base:
                            assert all(path.startswith(base + "/") for path in links), f"Unprefixed link: {route}: {links}"
                        expect(page.get_by_role("heading", level=1)).to_be_visible()
                        if route == "/":
                            for filename in ("capture-complete.png", "reader-source.png"):
                                shot = page.locator(f"img[src$='/assets/product/{filename}']")
                                expect(shot).to_have_attribute("src", f"{base}/assets/product/{filename}")
                                shot.scroll_into_view_if_needed()
                                page.wait_for_function(
                                    "(img) => img.complete && img.naturalWidth === 1366 && img.naturalHeight === 900",
                                    arg=shot.element_handle(),
                                )
                            page.evaluate("window.scrollTo(0, 0)")
                            page.wait_for_function("window.scrollY <= 1")
                        dimensions = page.evaluate(
                            """() => ({
                                viewport: document.documentElement.clientWidth,
                                root: document.documentElement.scrollWidth,
                                body: document.body.scrollWidth,
                                palette: getComputedStyle(document.documentElement).getPropertyValue('--bond').trim(),
                            })"""
                        )
                        assert max(dimensions["root"], dimensions["body"]) <= width + 1, f"Horizontal overflow: {width} {route}: {dimensions}"
                        assert dimensions["palette"].upper() == "#F6F5EF", f"Light palette drift: {route}"
                        shot = f"{width}-{route.strip('/').replace('/', '-') or 'home'}-light.png"
                        page.screenshot(path=args.output / shot, full_page=False, animations="disabled")
                        evidence["pages"].append({"width": width, "route": route, "dimensions": dimensions, "screenshot": shot})
                    page.goto(root + "/", wait_until="networkidle")
                    # Exercise real link navigation, not just direct page.goto.
                    compatibility = page.get_by_role("link", name="Explore the compatibility directory")
                    expect(compatibility).to_have_attribute("href", base + "/compatibility/")
                    compatibility.click()
                    expect(page).to_have_url(root + "/compatibility/")
                    expect(page.get_by_role("heading", level=1)).to_contain_text("One local library.")
                    page.wait_for_load_state("networkidle")
                    page.get_by_role("navigation", name="Breadcrumb").get_by_role("link", name="DocHarvest").click()
                    expect(page).to_have_url(root + "/")
                    page.wait_for_load_state("networkidle")
                    expect(page.get_by_text("Historical sample")).to_be_visible()
                    expect(page.get_by_label("Illustrative capture path")).to_be_visible()
                    expect(page.get_by_label("Captured Markdown excerpt")).to_contain_text("source_url:")
                    install = page.get_by_role("main").get_by_role("button", name="Install DocHarvest")
                    install.click()
                    modal = page.get_by_role("dialog", name="Install DocHarvest")
                    expect(modal).to_be_visible()
                    page.keyboard.press("Escape")
                    expect(modal).to_have_count(0)
                    expect(install).to_be_focused()
                    copy = page.get_by_role("button", name="Copy capture command")
                    copy.click()
                    expect(page.get_by_role("button", name="Copy capture command").filter(has_text="Copied").or_(page.get_by_text("Select the command to copy it manually."))).to_be_visible(timeout=3000)
                    cli = page.get_by_role("tab", name="CLI", exact=True)
                    cli.click()
                    page.keyboard.press("ArrowRight")
                    expect(page.get_by_role("tab", name="Desktop GUI")).to_be_focused()
                    expect(page.get_by_role("tabpanel", name="Desktop GUI")).to_contain_text("docharvest gui")
                    if width < 1152:
                        menu = page.get_by_role("button", name="Open navigation")
                        menu.click()
                        expect(page.get_by_role("navigation", name="Sections")).to_be_visible()
                        page.keyboard.press("Escape")
                        expect(menu).to_be_focused()
                        expect(menu).to_have_attribute("aria-expanded", "false")
                    page.get_by_role("button", name="Switch to Dark Mode").click()
                    expect(page.locator("html")).to_have_class(re.compile(r"\bdark\b"))
                    palette = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bond').trim()")
                    assert palette.upper() == "#0D1C19", f"Dark palette drift at {width}: {palette}"
                    page.reload(wait_until="networkidle")
                    expect(page.locator("html")).to_have_class(re.compile(r"\bdark\b"))
                    palette = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bond').trim()")
                    assert palette.upper() == "#0D1C19", f"Dark theme did not persist at {width}"
                    page.screenshot(path=args.output / f"{width}-home-dark.png", full_page=False, animations="disabled")
                    context.close()
                assert not failures, f"Page failures: {failures}"
                evidence["status"] = "passed"
    finally:
        evidence["failures"] = failures
        (args.output / "receipt.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
    print(f"Website smoke PASSED ({len(evidence['pages'])} page-width checks).")


if __name__ == "__main__":
    main()
