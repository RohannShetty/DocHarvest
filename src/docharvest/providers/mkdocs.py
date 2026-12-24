"""
MkDocs provider — detection for MkDocs and Material for MkDocs sites.

MkDocs specifics:
  - <meta name="generator" content="mkdocs..."> tag in <head>.
  - Material for MkDocs attributes (data-md-color-primary, md-container, md-content).
  - Search index available at /search/search_index.json.
  - Sitemaps at /sitemap.xml.

Extraction is declarative on the shared
:class:`~docharvest.providers.base.Provider`.
"""

import json
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .base import Provider, ProviderRegistry, decode_response, normalize_url


@ProviderRegistry.register
class MkDocsProvider(Provider):
    """Provider for MkDocs and Material for MkDocs documentation."""

    name = "mkdocs"
    priority = 70

    PROBE_MD = True
    SKIP_MD_LINKS = True
    EXTRA_CHROME_SELECTORS = (
        'header[class*="md-header"]',
        'div[class*="md-sidebar"]',
        'a[class*="headerlink"]',
        'a[class*="md-content__button"]',
    )
    CONTENT_SELECTORS = (
        'article[class*="md-content__inner"]',
        # Material's landing layout uses one parallax content wrapper with
        # multiple public content sections and an empty standard article.
        "div.mdx-parallax",
        'div[class*="md-content__inner"]',
        'div[class*="md-content"]',
        'main[class*="md-main"]',
        "article",
        "main",
        "body",
    )

    # ── Detection ───────────────────────────────────────────

    @classmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Detect an MkDocs site.

        Signals:
          1. ``<meta name="generator" content="mkdocs...">`` in <head>.
          2. Material for MkDocs markers: ``data-md-component``, ``md-content``,
             ``data-md-color-primary``, ``md-main``.
          3. Reference to ``search/search_index.json`` in script tags or assets.
        """
        lower_html = html.lower()
        if '<meta name="generator" content="mkdocs' in lower_html or '<meta name="generator" content="material for mkdocs' in lower_html:
            return True
        soup = BeautifulSoup(html[:5_000], "html.parser")
        gen = soup.find("meta", attrs={"name": "generator"})
        if gen and "mkdocs" in gen.get("content", "").lower():
            return True
        if "data-md-component" in lower_html or "data-md-color-primary" in lower_html:
            return True
        if 'class="md-content' in lower_html or 'class="md-main' in lower_html:
            return True
        if "search_index.json" in lower_html:
            return True
        return False

    # ── URL discovery ───────────────────────────────────────

    def discover_urls(self, base_url: str, session) -> set[str]:
        """Discover pages from search_index.json, sitemap.xml, or llms.txt."""
        from ..utils.discovery import discover_from_llms_txt, discover_from_sitemap, same_site

        base = base_url.rstrip("/")

        # 1. MkDocs' built-in search index is the most complete source.
        try:
            resp = session.get(f"{base}/search/search_index.json", timeout=20)
            if resp.status_code == 200:
                data = json.loads(decode_response(resp))
                urls: set[str] = set()
                for doc in data.get("docs", []):
                    location = doc.get("location", "")
                    if not location:
                        continue
                    full = urljoin(base + "/", location).split("#")[0]
                    if same_site(full, base_url):
                        urls.add(normalize_url(full))
                if urls:
                    return urls
        except Exception:
            pass

        # 2. Sitemap (handles sitemapindex + .gz through discovery).
        urls = discover_from_sitemap(base_url, session)
        if urls:
            return urls

        # 3. llms.txt
        return discover_from_llms_txt(base_url, session)
