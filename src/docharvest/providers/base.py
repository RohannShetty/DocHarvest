"""
Provider System — Abstract base class + registry for documentation site providers.

Each provider handles detection, link extraction, content extraction,
and optional URL discovery for a specific documentation platform.
"""

from abc import ABC, abstractmethod
import re
from urllib.parse import urljoin, urlparse, urlunparse, urldefrag

from bs4 import BeautifulSoup
from markdownify import markdownify as md


# ── URL Helpers ─────────────────────────────────────────────


def normalize_url(url: str) -> str:
    """Canonical dedup key for page URLs.

    Strips the fragment, collapses consecutive path slashes, removes the
    trailing slash and any ``.md`` suffix. The query string is KEPT so that
    distinct pages like ``/docs/api?page=2`` do not collapse into one
    (audit Critical #10). This is the single source of truth;
    ``utils.discovery.normalize_url`` delegates here.
    """
    url, _ = urldefrag(url)
    p = urlparse(url)
    path = re.sub(r"/+", "/", p.path)
    path = path.rstrip("/") or "/"
    if path.endswith(".md"):
        path = path[:-3] or "/"
    return urlunparse((p.scheme, p.netloc, path, p.query, "", ""))


def strip_www_prefix(host: str) -> str:
    """Remove a single leading ``www.`` from *host* (idempotent, prefix-only)."""
    return (host or "").removeprefix("www.")


def canonical_domain(raw: str) -> str:
    """Normalize any domain input or URL into a canonical domain string.

    Strips scheme, path, query, www prefix, trailing slashes, converts to lowercase,
    normalizes default ports (:80, :443), while preserving custom ports.
    """
    text = str(raw or "").strip()
    if not text:
        return ""
    if "://" in text:
        p = urlparse(text)
        netloc = p.netloc or p.path.split("/")[0]
    else:
        netloc = text.split("/")[0]
    # Strip www. prefix, lowercase hostname, preserve custom port
    netloc = strip_www_prefix(netloc.lower())
    # Normalize standard ports
    if netloc.endswith(":80"):
        netloc = netloc[:-3]
    elif netloc.endswith(":443"):
        netloc = netloc[:-4]
    return netloc


def content_probe_url(url: str) -> str:
    """Path-only form of *url* for ``<url>.md`` content probes.

    Query strings are part of page identity but not of the content export
    path, so probes must never carry them.
    """
    p = urlparse(normalize_url(url))
    return urlunparse((p.scheme, p.netloc, p.path, "", "", ""))


def is_md_url(url: str) -> bool:
    """Return True if the URL ends in .md."""
    return urlparse(url).path.endswith(".md")


def same_domain(url: str, base_url: str) -> bool:
    """Check if *url* is on the same domain as *base_url*."""
    return urlparse(url).netloc == urlparse(base_url).netloc


# ── Response decoding ───────────────────────────────────────


_WEAK_ENCODINGS = {"", "iso-8859-1", "latin-1", "ascii", "us-ascii"}


def decode_response(resp) -> str:
    """Return the response body as text, correcting missing/mislabeled charsets.

    ``requests`` defaults ``text/*`` responses without a ``charset`` parameter
    to ISO-8859-1, so UTF-8 bodies become mojibake. When the declared encoding
    is one of those weak defaults, re-decode using ``apparent_encoding``
    (content sniffing) instead.
    """
    declared = (getattr(resp, "encoding", None) or "").lower()
    if declared in _WEAK_ENCODINGS:
        apparent = getattr(resp, "apparent_encoding", None)
        if apparent:
            resp.encoding = apparent
    return resp.text


# ── Soft-200 sniffing ───────────────────────────────────────

_HTML_SNIFF_MARKERS = ("<html", "<head", "<body", "<div", "<script", "<meta ", "<iframe")
_SPA_SHELL_MARKERS = (
    '<div id="__next">',
    '<div id="root">',
    '<div id="app">',
    '<div id="__nuxt">',
    "<noscript>",
    "you need to enable javascript",
    "requires javascript to be enabled",
    "javascript is disabled",
    "skip to content",
)
_CHALLENGE_MARKERS = (
    "just a moment...",
    "attention required! | cloudflare",
    "cf-browser-verification",
    "challenge-running",
    "cf-please-wait",
    "datadome",
    "checking your browser",
    "shieldsquare",
    "incapsula",
)


def looks_like_html(text: str, content_type: str = "") -> bool:
    """Heuristic: does this ``.md`` payload actually contain HTML?

    Some SPA hosts answer ``<url>.md`` with a 200 and their HTML shell
    instead of markdown or a 404. Structural sniffing catches shells that
    skip the doctype.
    """
    if not text:
        return False
    if content_type and "text/html" in content_type.lower():
        return True
    head = text.lstrip()[:1000].lower()
    if head.startswith(("<!doctype html", "<html")):
        return True
    hits = sum(1 for marker in _HTML_SNIFF_MARKERS if marker in head)
    return hits >= 3


def looks_like_spa_shell(html: str) -> bool:
    """Return True if the HTML looks like a client-rendered SPA with empty text."""
    if not html:
        return False
    lower = html.lower()
    has_marker = any(m in lower for m in _SPA_SHELL_MARKERS)
    cleaned = re.sub(r"<(script|style|svg|noscript)[^>]*>.*?</\1>", "", lower, flags=re.DOTALL)
    text_only = re.sub(r"<[^>]+>", " ", cleaned).strip()
    words = text_only.split()
    if has_marker and len(words) < 60:
        return True
    if len(words) < 25 and ("<script" in lower or "<div id=" in lower):
        return True
    return False


def looks_like_challenge_or_blocked(html: str, status_code: int = 200) -> bool:
    """Return True if the response is an anti-bot challenge or Cloudflare/DataDome block."""
    if status_code in (403, 429, 503):
        return True
    if not html:
        return False
    lower = html.lower()
    return any(marker in lower for marker in _CHALLENGE_MARKERS)


# ── Abstract Provider ───────────────────────────────────────


class Provider(ABC):
    """Abstract base for documentation site providers.

    The link-extraction and HTML→Markdown pipelines are implemented once here;
    subclasses declare *what* is site-specific through class attributes and
    only override the pipeline when a site genuinely needs different logic.
    """

    name: str = ""
    priority: int = 0  # Higher = tried first during auto-detect

    # ── Declarative extraction contract ─────────────────────
    #: CSS selectors tried in order to locate the content root.
    CONTENT_SELECTORS: tuple[str, ...] = (
        "main",
        "article",
        'div[class*="md-content"]',
        'div[class*="rst-content"]',
        "div.content",
        "body",
    )
    #: Extra CSS selectors whose elements are removed before conversion.
    EXTRA_CHROME_SELECTORS: tuple[str, ...] = ()
    #: Tags always stripped from the document.
    CHROME_TAGS: tuple[str, ...] = ("nav", "footer", "aside", "script", "style")
    #: Try ``<url>.md`` before fetching HTML (native markdown endpoints).
    PROBE_MD: bool = False
    #: Regex removing permalink anchors from converted Markdown.
    CLEAN_PERMALINK_RE: re.Pattern[str] | None = re.compile(
        r"\s*\[(?:¶|#|⚓)\]\([^)]*\)| ¶(?=\n|$)"
    )
    #: Skip ``.md`` links during crawl-link extraction.
    SKIP_MD_LINKS: bool = False
    #: Path prefixes excluded from crawl-link extraction (site assets, …).
    EXCLUDE_PATH_PREFIXES: tuple[str, ...] = ()

    # ── Detection ───────────────────────────────────────────

    @classmethod
    @abstractmethod
    def detect(cls, url: str, html: str, session) -> bool:
        """Detect if this provider handles the given site.

        Args:
            url:   The page URL.
            html:  The fetched HTML of that page.
            session: A ``requests.Session`` for any follow-up fetches.
        """
        ...

    # ── Link extraction ─────────────────────────────────────

    def extract_links(
        self,
        url: str,
        html: str,
        path_scope: str | None = None,
        exclude_paths: list[str] | None = None,
    ) -> set[str]:
        """Extract same-domain links for crawling / discovery.

        ``path_scope`` is matched on segment boundaries: ``/docs`` matches
        ``/docs`` and ``/docs/x`` but never ``/docsx``.

        Args:
            url:           Page URL (used to resolve relative links).
            html:          HTML content of the page.
            path_scope:    Only keep links whose path starts with this prefix.
            exclude_paths: Skip links whose path contains any of these substrings.

        Returns:
            Set of absolute, same-domain URLs.
        """
        soup = BeautifulSoup(html, "html.parser")
        base_domain = urlparse(url).netloc
        links: set[str] = set()

        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith(("javascript:", "mailto:", "tel:", "data:")):
                continue
            full = urljoin(url, href)
            parsed = urlparse(full)
            if parsed.netloc != base_domain:
                continue
            if parsed.fragment and not parsed.path and not parsed.query:
                continue
            if self.SKIP_MD_LINKS and is_md_url(full):
                continue
            if any(parsed.path.startswith(p) for p in self.EXCLUDE_PATH_PREFIXES):
                continue
            if path_scope and not _path_in_scope(parsed.path, path_scope):
                continue
            if exclude_paths and any(ex in parsed.path for ex in exclude_paths):
                continue
            links.add(full)

        return links

    # ── Content extraction ──────────────────────────────────

    def extract_content(self, url: str, session) -> str:
        """Fetch and extract clean markdown content from a URL.

        When :attr:`PROBE_MD` is set, ``<url>.md`` is tried first; a soft-200
        HTML shell from that endpoint is rejected via :func:`looks_like_html`.

        Args:
            url:     The page URL.
            session: A ``requests.Session`` to use for fetching.

        Returns:
            Clean markdown text, or ``""`` on failure.
        """
        if self.PROBE_MD:
            md_url = content_probe_url(url) + ".md"
            try:
                resp = session.get(md_url, timeout=20)
                if resp.status_code == 200:
                    text = decode_response(resp)
                    ctype = resp.headers.get("Content-Type", "")
                    if not looks_like_html(text, ctype):
                        return self.clean_probe_markdown(text)
            except Exception:
                pass

        try:
            resp = session.get(url, timeout=20)
            if resp.status_code != 200:
                return ""
            html = decode_response(resp)
        except Exception:
            return ""

        return self._extract_md_from_html(html)

    def clean_probe_markdown(self, text: str) -> str:
        """Clean a native ``.md`` probe body (overridable per site)."""
        return self._clean_markdown(text)

    @classmethod
    def _extract_md_from_html(cls, html: str) -> str:
        """Convert HTML to markdown using the class's declarative selectors."""
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup.find_all(list(cls.CHROME_TAGS)):
            tag.decompose()
        for selector in cls.EXTRA_CHROME_SELECTORS:
            for el in soup.select(selector):
                el.decompose()

        main = None
        for selector in cls.CONTENT_SELECTORS:
            main = soup.select_one(selector)
            if main is not None:
                break
        body = str(main) if main is not None else html
        markdown = md(body, heading_style="ATX")
        return cls._clean_markdown(markdown)

    @classmethod
    def _clean_markdown(cls, text: str) -> str:
        """Strip permalink anchors and normalise blank-line runs."""
        if cls.CLEAN_PERMALINK_RE is not None:
            text = cls.CLEAN_PERMALINK_RE.sub("", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    # ── Optional overrides ──────────────────────────────────

    def discover_urls(self, base_url: str, session) -> set[str]:
        """Discover all URLs without BFS-crawling (llms.txt, sitemap, etc.).

        Returns empty set by default — engine falls back to BFS.
        """
        return set()

    def extract_title(self, content: str, url: str) -> str:
        """Extract a human-readable title from markdown content or URL."""
        m = re.search(r"^# (.+)", content, re.MULTILINE)
        if m:
            return m.group(1).strip()
        return url.rstrip("/").split("/")[-1] or "Home"


def _path_in_scope(path: str, scope: str) -> bool:
    """Segment-safe prefix match: ``/docs`` matches ``/docs``/``/docs/x``."""
    normalized = (scope or "").rstrip("/")
    if not normalized:
        return True
    return path == normalized or path.startswith(normalized + "/")


# ── Registry ────────────────────────────────────────────────


class ProviderRegistry:
    """Registry for auto-detecting and retrieving providers by name."""

    _providers: list[type[Provider]] = []

    @classmethod
    def register(cls, provider_cls: type[Provider]):
        """Register a provider class (keeps list sorted by priority descending)."""
        cls._providers.append(provider_cls)
        cls._providers.sort(key=lambda p: p.priority, reverse=True)
        return provider_cls

    @classmethod
    def detect(cls, url: str, session) -> Provider:
        """Fetch *url*, try each registered provider, return first match.

        On root-fetch failure every provider still gets a chance to decide
        from its own signals before the Generic fallback wins.
        """
        html = ""
        try:
            resp = session.get(url, timeout=20)
            if resp.status_code == 200:
                html = decode_response(resp)
        except Exception:
            html = ""

        for p_cls in cls._providers:
            try:
                if p_cls.detect(url, html, session):
                    return p_cls()
            except Exception:
                continue
        return cls._providers[-1]()  # Generic fallback

    @classmethod
    def get_by_name(cls, name: str) -> type[Provider]:
        """Look up a provider class by its ``name`` attribute."""
        for p_cls in cls._providers:
            if p_cls.name.lower() == name.lower():
                return p_cls
        raise ValueError(f"Unknown provider: {name}")

    @classmethod
    def list_names(cls) -> list[str]:
        """Return provider names in priority order."""
        return [p.name for p in cls._providers]
