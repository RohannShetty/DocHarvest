"""
Generic fallback provider — handles any documentation site that doesn't
match a specific provider.

This provider always returns True from detect(), so it sits at the bottom
of the priority list as a catch-all. Link extraction and the HTML→Markdown
pipeline come from :class:`~docharvest.providers.base.Provider`.
"""

from .base import Provider, ProviderRegistry


@ProviderRegistry.register
class GenericProvider(Provider):
    """Catch-all provider for any documentation site."""

    name = "generic"
    priority = 0  # Lowest — only used when nothing else matches

    # ── Detection ───────────────────────────────────────────

    @classmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Always returns True — this is the catch-all fallback."""
        return True

    # ── URL discovery ───────────────────────────────────────

    def discover_urls(self, base_url: str, session) -> set[str]:
        """Try sitemap discovery, then llms.txt; empty triggers BFS."""
        from ..utils.discovery import discover_from_llms_txt, discover_from_sitemap

        urls = discover_from_sitemap(base_url, session)
        if urls:
            return urls
        return discover_from_llms_txt(base_url, session)
