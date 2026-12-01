"""
Docusaurus provider — detection for Docusaurus-powered documentation sites.

Docusaurus specifics:
  - <meta name="docusaurus"> tag in <head>.
  - CSS class ``theme-doc-markdown`` on content wrapper.
  - Always generates ``/sitemap.xml``.
  - Permalink anchors with ``¶`` character.

Extraction is declarative on the shared
:class:`~docharvest.providers.base.Provider`.
"""

from .base import Provider, ProviderRegistry


@ProviderRegistry.register
class DocusaurusProvider(Provider):
    """Provider for Docusaurus-powered documentation."""

    name = "docusaurus"
    priority = 80

    PROBE_MD = True
    CONTENT_SELECTORS = (
        "article",
        'main[role="main"]',
        'div[class*="theme-doc-markdown"]',
        'div[class*="markdown"]',
        "main",
        "body",
    )

    # ── Detection ───────────────────────────────────────────

    @classmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Detect a Docusaurus site.

        Signals:
          1. ``<meta name="docusaurus">`` in <head>.
          2. CSS class ``theme-doc-markdown`` somewhere in the HTML.
          3. ``docusaurus-theme-`` substring in any class or attribute.
        """
        lower_html = html.lower()
        if '<meta name="docusaurus"' in lower_html:
            return True
        if "theme-doc-markdown" in lower_html:
            return True
        if "docusaurus-theme-" in lower_html:
            return True
        return False

    # ── URL discovery ───────────────────────────────────────

    def discover_urls(self, base_url: str, session) -> set[str]:
        """Discover pages from the Docusaurus ``/sitemap.xml``."""
        from ..utils.discovery import discover_from_sitemap

        return discover_from_sitemap(base_url, session)
