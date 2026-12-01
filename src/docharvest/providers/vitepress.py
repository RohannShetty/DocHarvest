"""
VitePress provider — detection for VitePress-powered documentation sites.

VitePress specifics:
  - <meta name="generator" content="VitePress..."> in <head>.
  - window.__VP_HASH_MAP__ or window.__VP_SITE_DATA__ in <script>.
  - Default theme classes: VPContent, VPDoc, vp-doc, VPSidebar.
  - Generates /sitemap.xml and /llms.txt when configured.

Extraction is declarative on the shared
:class:`~docharvest.providers.base.Provider`.
"""

from bs4 import BeautifulSoup

from .base import Provider, ProviderRegistry


@ProviderRegistry.register
class VitePressProvider(Provider):
    """Provider for VitePress-powered documentation."""

    name = "vitepress"
    priority = 72

    PROBE_MD = True
    EXTRA_CHROME_SELECTORS = (
        '[class*="VPNav"]',
        '[class*="VPSidebar"]',
        '[class*="VPLocalNav"]',
        '[class*="VPDocAside"]',
        '[class*="header-anchor"]',
    )
    CONTENT_SELECTORS = (
        'div[class*="vp-doc"]',
        'main[class*="vp-doc"]',
        'div[class*="VPDoc"]',
        'div[class*="VPContent"]',
        "article",
        "main",
        "body",
    )

    # ── Detection ───────────────────────────────────────────

    @classmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Detect a VitePress site.

        Signals:
          1. ``<meta name="generator" content="VitePress...">`` in <head>.
          2. ``window.__VP_HASH_MAP__`` or ``window.__VP_SITE_DATA__`` in JavaScript.
          3. Standard VitePress classes: ``VPContent``, ``VPDoc``, ``vp-doc``.
          4. VitePress script chunks: ``/assets/chunks/theme.`` or ``vitepress`` in bundle scripts.
        """
        lower_html = html.lower()
        if '<meta name="generator" content="vitepress' in lower_html:
            return True
        soup = BeautifulSoup(html[:5_000], "html.parser")
        gen = soup.find("meta", attrs={"name": "generator"})
        if gen and "vitepress" in gen.get("content", "").lower():
            return True
        if "__vp_hash_map__" in lower_html or "__vp_site_data__" in lower_html:
            return True
        if 'class="vpcontent' in lower_html or 'class="vpdoc' in lower_html or 'class="vp-doc' in lower_html:
            return True
        if "vitepress" in lower_html and ("vpsidebar" in lower_html or "vpnav" in lower_html):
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
