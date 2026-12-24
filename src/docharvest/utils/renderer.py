"""
Headless browser rendering module for client-rendered documentation sites (SPAs).

Optional dependency: playwright (``pip install docharvest[render]``).
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger("docharvest.render")


def is_render_available() -> bool:
    """Return True if Playwright is installed and importable."""
    try:
        import playwright.sync_api  # noqa: F401
        return True
    except ImportError:
        return False


class HeadlessRenderer:
    """Headless browser renderer using Playwright for client-rendered documentation."""

    def __init__(self, headless: bool = True, browser_type: str = "chromium") -> None:
        self.headless = headless
        self.browser_type = browser_type
        self._p = None
        self._browser = None

    def open(self) -> "HeadlessRenderer":
        """Start Playwright and launch the browser once; returns self."""
        if getattr(self, "_p", None) is not None:
            return self
        from playwright.sync_api import sync_playwright

        self._p = sync_playwright().start()
        launcher = getattr(self._p, self.browser_type, self._p.chromium)
        self._browser = launcher.launch(headless=self.headless)
        return self

    def close(self) -> None:
        b, p = getattr(self, "_browser", None), getattr(self, "_p", None)
        try:
            if b is not None:
                b.close()
        finally:
            try:
                if p is not None:
                    p.stop()
            finally:
                self._browser, self._p = None, None

    def __enter__(self) -> "HeadlessRenderer":
        return self.open()

    def __exit__(self, *exc) -> bool:
        self.close()
        return False

    def render_url(
        self,
        url: str,
        timeout_ms: int = 25000,
        wait_selector: Optional[str] = None,
        request_guard=None,
    ) -> str:
        """Render a URL using headless Chromium and return fully populated DOM HTML.

        Args:
            url: Page URL to fetch and render.
            timeout_ms: Maximum wait time in milliseconds.
            wait_selector: Optional CSS selector to wait for (e.g. "main, article").

        Returns:
            Rendered HTML string from the page.
        """
        if not is_render_available():
            raise RuntimeError(
                "Headless rendering requires Playwright. Install it with: "
                'pip install "docharvest[render]" && playwright install chromium'
            )

        if getattr(self, "_browser", None) is None:
            self.open()
        browser = self._browser

        from .crawl_policy import USER_AGENT
        context = browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1280, "height": 800},
            service_workers="block",
        )
        if request_guard is not None:
            # Restrict each navigation and subrequest, not just the seed.
            # No credentials or browser profile are inherited.
            def route_request(route):
                try:
                    if route.request.method not in ("GET", "HEAD"):
                        route.abort()
                        return
                    request_guard(route.request.url)
                    # Playwright may not invoke a route handler on subsequent
                    # redirect hops. Never allow the browser to follow them.
                    # A guarded fetch with zero redirects avoids offsite egress.
                    fetched = route.fetch(max_redirects=0, max_retries=0)
                    if 300 <= fetched.status < 400 and fetched.status != 304:
                        route.abort()
                        return
                    route.fulfill(response=fetched)
                except Exception:
                    route.abort()
            context.route("**/*", route_request)
            if hasattr(context, "route_web_socket"):
                context.route_web_socket("**/*", lambda route: route.close())
            else:
                # Older browser APIs cannot block WebSocket egress reliably.
                context.close()
                raise RuntimeError("Safe rendering requires a Playwright version with WebSocket routing.")

        try:
            page = context.new_page()
            page.set_default_timeout(timeout_ms)

            # Navigate with domcontentloaded
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)

            # Wait for network idle state (essential for client-rendered React/Vite SPAs)
            try:
                page.wait_for_load_state("networkidle", timeout=min(timeout_ms, 8000))
            except Exception:
                pass

            # Wait for main content selector or populated text
            if wait_selector:
                try:
                    page.wait_for_selector(wait_selector, timeout=min(timeout_ms, 6000))
                except Exception:
                    pass
            else:
                try:
                    page.wait_for_function(
                        "() => (document.querySelector('main, article, div.content, div.md-content, [role=\"main\"], div#root')?.innerText?.trim().length || 0) > 60",
                        timeout=min(timeout_ms, 6000),
                    )
                except Exception:
                    pass

            if request_guard is not None:
                request_guard(page.url)
            return page.content()
        finally:
            context.close()
