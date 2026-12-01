"""
GitBook provider — detection, link extraction, and content extraction
for GitBook-hosted documentation sites.

GitBook specifics:
  - React / Next.js front-end (HTML is sparse; .md exports are preferred).
  - Asset URLs include ``gitbook.net``.
  - Agent Instructions boilerplate appended to .md exports.
  - /llms.txt available for URL discovery.

The shared extraction pipeline lives in
:class:`~docharvest.providers.base.Provider`; this module only declares the
GitBook-specific selectors and the ``.md`` probe.
"""

import re

from bs4 import BeautifulSoup

from .base import Provider, ProviderRegistry


# ── Agent Instructions boilerplate ──────────────────────────

_AGENT_BOILERPLATE = re.compile(
    r"---\s*\n# Agent Instructions\s*\n.*?(?:\n---\s*\n?|\Z)",
    re.DOTALL,
)
_AGENT_BOILERPLATE_SIMPLE = re.compile(
    r"# Agent Instructions\s*\n.*?(?:\n---\s*\n?|\Z)",
    re.DOTALL,
)
_LLM_REF_LINE = re.compile(
    r"^>?\s*For the complete documentation index, see \[llms\.txt\].*$",
    re.MULTILINE,
)


def strip_agent_boilerplate(text: str) -> str:
    """Remove GitBook Agent Instructions boilerplate from .md content."""
    text = text.replace("\r\n", "\n")
    text = _AGENT_BOILERPLATE.sub("", text)
    text = _AGENT_BOILERPLATE_SIMPLE.sub("", text)
    text = _LLM_REF_LINE.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ── Provider ────────────────────────────────────────────────


@ProviderRegistry.register
class GitBookProvider(Provider):
    """Provider for GitBook-hosted documentation."""

    name = "gitbook"
    priority = 100

    PROBE_MD = True
    SKIP_MD_LINKS = True
    EXCLUDE_PATH_PREFIXES = ("/~gitbook",)
    CONTENT_SELECTORS = (
        "main",
        "article",
        'div[class*="md-content"]',
        "div.content",
        "body",
    )

    # ── Detection ───────────────────────────────────────────

    @classmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Detect a GitBook site.

        Signals:
          1. ``gitbook.net`` in any asset URL within the first 5 000 chars of HTML.
          2. ``window.__gitbook`` in a <script> tag.
          3. ``<meta name="generator" content="...gitbook...">`` tag.
        """
        lower_html = html[:5_000].lower()
        if "gitbook.net" in lower_html:
            return True
        if "window.__gitbook" in html:
            return True
        soup = BeautifulSoup(html[:5_000], "html.parser")
        gen = soup.find("meta", attrs={"name": "generator"})
        if gen and gen.get("content", "").lower().find("gitbook") != -1:
            return True
        return False

    # ── URL discovery ───────────────────────────────────────

    def discover_urls(self, base_url: str, session) -> set[str]:
        """Discover pages from GitBook's /llms.txt."""
        from ..utils.discovery import discover_from_llms_txt

        return discover_from_llms_txt(base_url, session)

    # ── Content ─────────────────────────────────────────────

    def clean_probe_markdown(self, text: str) -> str:
        """Strip GitBook's Agent Instructions boilerplate from .md exports."""
        return strip_agent_boilerplate(text)
