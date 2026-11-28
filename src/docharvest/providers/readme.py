"""
ReadMe provider — detection for ReadMe.io / ReadMe.com documentation portals.

ReadMe specifics:
  - Assets on cdn.readme.io or hub.readme.com.
  - Distinct hub layout: id="hub-container", class="hub-header", class="hub-reference".
  - Dedicated API reference and guide views.
  - Sitemaps at /sitemap.xml and /llms.txt.

Extraction is declarative on the shared
:class:`~docharvest.providers.base.Provider`.
"""

from bs4 import BeautifulSoup

from .base import Provider, ProviderRegistry


@ProviderRegistry.register
class ReadMeProvider(Provider):
    """Provider for ReadMe.io / ReadMe.com documentation hubs."""

    name = "readme"
    priority = 65

    PROBE_MD = True
    EXTRA_CHROME_SELECTORS = (
        '[class*="hub-header"]',
        '[class*="hub-sidebar"]',
        '[class*="hub-search"]',
        '[class*="suggest-edits"]',
        '[class*="page-next-previous"]',
    )
    CONTENT_SELECTORS = (
        'article[class*="hub-content"]',
        'div[class*="hub-content"]',
        'div[class*="markdown-body"]',
        "div#content-container",
        "article",
        "main",
        "body",
    )

    # ── Detection ───────────────────────────────────────────

    @classmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Detect a ReadMe.io / ReadMe.com site.

        Signals:
          1. ``<meta name="generator" content="ReadMe...">`` in <head>.
          2. References to ``readme.io`` or ``readme.com`` in <script> or <link> assets.
          3. ReadMe DOM elements: ``id="hub-container"``, ``class="hub-header"``,
             ``class="hub-reference"``, ``window.__README_METRICS__``.
        """
        lower_html = html.lower()
        if '<meta name="generator" content="readme' in lower_html:
            return True
        soup = BeautifulSoup(html[:10_000], "html.parser")
        gen = soup.find("meta", attrs={"name": "generator"})
        if gen and "readme" in gen.get("content", "").lower():
            return True
        if "hub.readme.com" in lower_html or "cdn.readme.io" in lower_html or "assets.readme.io" in lower_html:
            return True
        if (
            "hub-container" in lower_html
            or "hub-header" in lower_html
            or "hub-reference" in lower_html
            or "theme-readme" in lower_html
            or "rm-article" in lower_html
            or "rm-markdown" in lower_html
        ):
            return True
        if "__readme_metrics__" in lower_html or "readme-content" in lower_html:
            return True
        return False

    # ── URL discovery ───────────────────────────────────────

    def discover_urls(self, base_url: str, session) -> set[str]:
        """Discover pages from /sitemap.xml or /llms.txt."""
        from ..utils.discovery import discover_from_llms_txt, discover_from_sitemap

        urls = discover_from_sitemap(base_url, session)
        if urls:
            return urls
        return discover_from_llms_txt(base_url, session)
