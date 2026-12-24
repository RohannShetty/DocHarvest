"""
Nextra provider — detection for Nextra (Next.js docs framework) sites.

Nextra specifics:
  - <meta name="generator" content="Nextra..."> in <head>.
  - Class names: nextra-content, nextra-body, nextra-breadcrumb, nextra-callout.
  - Built on Next.js (__NEXT_DATA__ contains nextra metadata).
  - Sitemaps at /sitemap.xml and /llms.txt.

Extraction is declarative on the shared
:class:`~docharvest.providers.base.Provider`.
"""

from bs4 import BeautifulSoup

from .base import Provider, ProviderRegistry


@ProviderRegistry.register
class NextraProvider(Provider):
    """Provider for Nextra-powered documentation."""

    name = "nextra"
    priority = 75

    PROBE_MD = True
    # Match chrome class tokens, not substrings inside utility classes such as
    # x:min-h-[calc(100vh-var(--nextra-navbar-height))] on a content article.
    EXTRA_CHROME_SELECTORS = (
        ".nextra-breadcrumb",
        ".nextra-breadcrumbs",
        ".nextra-nav",
        ".nextra-nav-container",
        ".nextra-navbar",
        ".nextra-navbar-blur",
        ".nextra-toc",
        ".nextra-toc-container",
    )
    CONTENT_SELECTORS = (
        'article[class*="nextra-content"]',
        'div[class*="nextra-content"]',
        'main[class*="nextra-content"]',
        'article[class*="nextra-body"]',
        'div[class*="nextra-body"]',
        "article",
        "main",
        "body",
    )

    # ── Detection ───────────────────────────────────────────

    @classmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Detect a Nextra site.

        Signals:
          1. ``<meta name="generator" content="Nextra...">`` in <head>.
          2. Class names containing ``nextra-content``, ``nextra-body``, or ``nextra-``.
          3. Nextra indicators inside ``__NEXT_DATA__`` script payload.
        """
        lower_html = html.lower()
        if '<meta name="generator" content="nextra' in lower_html:
            return True
        soup = BeautifulSoup(html[:5_000], "html.parser")
        gen = soup.find("meta", attrs={"name": "generator"})
        if gen and "nextra" in gen.get("content", "").lower():
            return True
        if "nextra-content" in lower_html or "nextra-body" in lower_html or "nextra-breadcrumb" in lower_html:
            return True
        if "nextra" in lower_html and "__next_data__" in lower_html:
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
