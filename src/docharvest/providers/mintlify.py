"""Mintlify provider — detection for Mintlify-powered documentation sites.

Mintlify specifics:
- /llms.txt available for URL discovery (like GitBook).
- .md export available (like GitBook).
- Detected via "mintlify" in window.__MINTLIFY or meta generator tag.

Extraction is declarative on the shared
:class:`~docharvest.providers.base.Provider`.
"""

import re

from bs4 import BeautifulSoup

from .base import Provider, ProviderRegistry


@ProviderRegistry.register
class MintlifyProvider(Provider):
    """Provider for Mintlify-powered documentation."""

    name = "mintlify"
    priority = 90

    PROBE_MD = True
    CONTENT_SELECTORS = (
        "article",
        "main",
        'div[class*="content"]',
        "body",
    )

    # ── Detection ───────────────────────────────────────────

    @classmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Detect a Mintlify site.

        Signals:
          1. ``window.__MINTLIFY`` / ``__mintlify`` in JavaScript/HTML.
          2. ``<meta name="generator" content="...Mintlify...">`` tag.
          3. Mintlify CDN / asset references in ``<script src="...">``, ``<link href="...">``,
             such as ``cdn.mintlify.com``, ``mintlify.app``, or ``mintlify-assets``.
          4. ``id="__mintlify"``, ``id="mintlify-content"``, or ``data-mintlify`` attributes.
          5. Script tags loading ``mint.json`` configuration.

        A prose mention in body paragraph text is deliberately NOT a signal.
        """
        lower_html = html.lower()
        if "window.__mintlify" in lower_html or "__mintlify_config" in lower_html:
            return True
        if "data-mintlify" in lower_html or 'id="__mintlify"' in lower_html or 'id="mintlify-content"' in lower_html:
            return True
        if "cdn.mintlify.com" in lower_html or "mintlify.app" in lower_html or "mintlify-assets" in lower_html:
            return True
        if re.search(r"<(?:script|link)[^>]+mintlify", lower_html):
            return True
        soup = BeautifulSoup(html[:5_000], "html.parser")
        gen = soup.find("meta", attrs={"name": "generator"})
        if gen and "mintlify" in gen.get("content", "").lower():
            return True
        return False

    # ── URL discovery ───────────────────────────────────────

    def discover_urls(self, base_url: str, session) -> set[str]:
        """Discover pages from /llms.txt (preferred) or /sitemap.xml."""
        from ..utils.discovery import discover_from_llms_txt, discover_from_sitemap

        urls = discover_from_llms_txt(base_url, session)
        if urls:
            return urls
        return discover_from_sitemap(base_url, session)
