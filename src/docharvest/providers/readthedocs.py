"""
ReadTheDocs provider — detection for ReadTheDocs / Sphinx docs sites.

RTD specifics:
  - Body class or div classes containing ``readthedocs``.
  - docutils-generated HTML with sidebar ``div.sphinxsidebar``.
  - Always generates ``/sitemap.xml``.
  - Breadcrumbs + "Read the Docs" footer text.

Extraction is declarative on the shared
:class:`~docharvest.providers.base.Provider`.
"""

import re

from .base import Provider, ProviderRegistry


@ProviderRegistry.register
class ReadTheDocsProvider(Provider):
    """Provider for ReadTheDocs / Sphinx-powered documentation."""

    name = "readthedocs"
    priority = 60

    EXTRA_CHROME_SELECTORS = (
        "div.header",
        "div.sphinxsidebar",
        'div[class*="breadcrumb"]',
        'div[class*="rst-footer"]',
        "footer",
    )
    CONTENT_SELECTORS = (
        "div.document",
        "div.body",
        'div[class*="section"]',
        "main",
        "body",
    )

    # ── Detection ───────────────────────────────────────────

    @classmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Detect a ReadTheDocs site.

        Signals (tightened):
          1. Sphinx/docutils hallmarks: ``sphinxsidebar``, ``class="document"``.
          2. An RTD asset/embed reference inside a ``<script>`` or ``<link>``
             tag — outbound hyperlinks and prose mentions do NOT count.
          3. Sphinx ``div.body`` container together with explicit footer credit.
        """
        lower_html = html.lower()
        if "sphinxsidebar" in lower_html or 'class="document' in lower_html:
            return True
        if re.search(r"<(?:script|link)[^>]+readthedocs", lower_html):
            return True
        if '<div class="body"' in lower_html and "read the docs" in lower_html:
            return True
        return False

    # ── URL discovery ───────────────────────────────────────

    def discover_urls(self, base_url: str, session) -> set[str]:
        """Discover pages from the ReadTheDocs ``/sitemap.xml``."""
        from ..utils.discovery import discover_from_sitemap

        return discover_from_sitemap(base_url, session)
