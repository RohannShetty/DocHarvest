"""Download engine — orchestrates discovery, downloading, extraction, and storage.

Provides stream_download() as the main entry point for CLI, GUI, and MCP.
"""

import logging
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests

from docharvest.identity import (
    canonical_domain,
    is_md_url,
    normalize_url,
    same_domain,
)
from docharvest.providers import Provider, detect_provider, ProviderRegistry
from docharvest.providers.base import (
    decode_response,
    looks_like_challenge_or_blocked,
    looks_like_spa_shell,
)
from docharvest.utils import create_session
from docharvest.utils.config import CAPTURE_DEFAULTS
from docharvest.utils.discovery import discover_from_llms_txt, discover_from_sitemap
from docharvest.utils.crawl_policy import CrawlPolicyError, guarded_session

logger = logging.getLogger(__name__)

# Language codes that appear as URL path segments on multi-language docs
# sites. Pages under any of these segments are treated as translations and
# excluded from English crawls.
_LANG_CODES = frozenset({
    "zh", "zh-cn", "zh-tw", "zh-hans", "zh-hant",
    "ko", "ja", "de", "es", "fr", "it", "da", "pl", "ru",
    "uk", "ar", "nb", "pt", "pt-br", "th", "tr", "vi", "id", "hi",
    "nl", "sv", "cs", "hu", "ro", "el", "he", "fa", "bn",
    "ta", "te", "mr", "gu", "kn", "ml", "pa", "ur", "sw",
    "fi", "no", "ca", "eu", "gl", "af", "sq", "am", "az",
    "be", "bg", "bs", "cy", "et", "ga", "hy", "is", "ka",
    "kk", "km", "ky", "lo", "lt", "lv", "mk", "mn", "my",
    "ne", "ps", "si", "sk", "sl", "sr", "tl", "uz", "yo",
    "zu", "ha", "ig", "mg", "sn", "st", "xh",
})


def _as_prefixes(value) -> tuple[str, ...]:
    """Normalise a scope/exclude argument (str | iterable | None) to a tuple."""
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(value)


def _matches_prefix(path: str, prefix: str) -> bool:
    """Segment-boundary prefix match: ``/docs`` matches ``/docs`` and
    ``/docs/x`` but never ``/docsx``."""
    prefix = prefix.rstrip("/")
    if prefix == "":
        return True  # "/" or "" scopes everything
    return path == prefix or path.startswith(prefix + "/")


def _within_scope(path: str, prefixes: tuple[str, ...]) -> bool:
    if not prefixes:
        return True
    return any(_matches_prefix(path, p) for p in prefixes)


def _is_excluded(path: str, patterns: tuple[str, ...]) -> bool:
    return any(pat in path for pat in patterns)


def _segment_is_lang(u: str, exempt_langs: frozenset[str] = frozenset()) -> bool:
    """True if any non-exempt path segment of *u* is a language code."""
    segments = [s.replace("_", "-").lower() for s in urlparse(u).path.split("/") if s]
    return any(seg in _LANG_CODES and seg not in exempt_langs for seg in segments)


class _ThreadLocalSession:
    """Per-thread ``requests.Session`` proxy so workers never share one Session."""

    def __init__(self, factory):
        self._factory = factory
        self._local = threading.local()
        self._sessions: list[requests.Session] = []
        self._lock = threading.Lock()
        self._current()

    def _current(self) -> requests.Session:
        sess = getattr(self._local, "session", None)
        if sess is None:
            sess = self._factory()
            self._local.session = sess
            with self._lock:
                self._sessions.append(sess)
        return sess

    def get(self, *args, **kwargs):
        return self._current().get(*args, **kwargs)

    def __getattr__(self, name: str):
        return getattr(self._current(), name)

    def close_all(self) -> None:
        with self._lock:
            sessions = list(self._sessions)
            self._sessions.clear()
        for sess in sessions:
            try:
                sess.close()
            except Exception:
                pass


class _SingleCallSession:
    """Forwards to *session* while capturing the last response for *target_url*."""

    def __init__(self, session, target_url: str):
        self._session = session
        self._target_url = target_url
        self.last_response = None
        self._prefetched = None
        self.responses = []

    def prefetch(self):
        self._prefetched = self.get(self._target_url)
        return self._prefetched

    def get(self, url: str, **kwargs):
        if url == self._target_url and self._prefetched is not None:
            resp, self._prefetched = self._prefetched, None
        else:
            resp = self._session.get(url, **kwargs)
        if url == self._target_url:
            self.last_response = resp
        self.responses.append((url, resp))
        return resp

    def __getattr__(self, name: str):
        return getattr(self._session, name)


def _build_pooled_session(timeout: float, workers: int) -> requests.Session:
    """Create a session whose HTTP/HTTPS pools can serve *workers* threads."""
    sess = create_session(timeout=timeout)
    pool_size = max(10, workers)
    adapters = getattr(sess, "adapters", None)
    if isinstance(adapters, dict):
        from docharvest.utils.retry import TimeoutHTTPAdapter

        for prefix in ("https://", "http://"):
            existing = adapters.get(prefix)
            if isinstance(existing, TimeoutHTTPAdapter):
                sess.mount(
                    prefix,
                    TimeoutHTTPAdapter(
                        timeout=existing.timeout,
                        max_retries=existing.max_retries,
                        pool_connections=pool_size,
                        pool_maxsize=pool_size,
                    ),
                )
    return sess


_MD_LINK_RE = re.compile(r"\[([^\]]*)\]\(\s*([^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")


def rewrite_markdown_links(md_text: str, page_url: str) -> str:
    """Rewrite markdown links for the downloaded book.

    - Relative hrefs are resolved against *page_url*.
    - Same-site links become relative markdown paths between pages.
    - Anchor-only links are stripped down to their link text.
    - External links are left absolute.
    """
    def _rel_site_path(target_path: str, page_path: str) -> str:
        import posixpath

        target = "/" + target_path.lstrip("/")
        page_dir = posixpath.dirname("/" + page_path.lstrip("/"))
        if page_dir == "/":
            return target.lstrip("/")
        return posixpath.relpath(target, page_dir)

    def _sub(m: re.Match) -> str:
        text, href = m.group(1), m.group(2)
        if href.startswith(("mailto:", "javascript:", "tel:", "data:")):
            return m.group(0)
        parsed = urlparse(href)
        if not parsed.scheme and not parsed.netloc and href.startswith("#"):
            return text  # anchor-only → keep the text
        absolute = urljoin(page_url, href)
        if same_domain(absolute, page_url):
            t_parsed = urlparse(absolute)
            suffix = ("?" + t_parsed.query) if t_parsed.query else ""
            if t_parsed.fragment:
                suffix += "#" + t_parsed.fragment
            return f"[{text}]({_rel_site_path(t_parsed.path, urlparse(page_url).path)}{suffix})"
        return f"[{text}]({absolute})"

    return _MD_LINK_RE.sub(_sub, md_text)


def _bfs_crawl(
    start_url: str,
    provider,
    session: requests.Session,
    max_pages: int | None = 500,
    path_scope: str | tuple[str, ...] | list[str] | None = None,
    exclude_paths: str | tuple[str, ...] | list[str] | None = None,
    timeout: float = 20.0,
    cancel_check: Optional[callable] = None,
    progress_callback: Optional[callable] = None,
    page_allowed=None,
) -> list[str]:
    """BFS crawl from *start_url*, extracting same-domain ``<a>`` links.

    Uses the provider's ``extract_links`` method when available, otherwise
    falls back to generic ``<a href>`` extraction via BeautifulSoup.
    Anchor-only links are stripped before enqueueing; ``path_scope`` and
    ``exclude_paths`` are enforced on every enqueued link.

    Args:
        start_url:     The root URL to begin crawling.
        provider:      Provider instance (used for ``extract_links`` if available).
        session:       A ``requests.Session``.
        max_pages:     Safety cap on pages to enqueue; ``None`` = unlimited.
        path_scope:    Optional path prefix(es) to restrict URLs to.
        exclude_paths: Path substrings to skip.
        timeout:       Per-request timeout in seconds.
        cancel_check:  Optional callback returning True when crawl is aborted.
        progress_callback: Optional progress update callback.

    Returns:
        A de-duplicated list of discovered URLs (normalised), in crawl order.
    """
    from collections import deque
    from urllib.parse import urlunparse
    from bs4 import BeautifulSoup

    scope_prefixes = _as_prefixes(path_scope)
    # If no explicit scope was given but the start URL has a subpath (e.g. /docs/latest),
    # default to the start URL's path so generic crawler doesn't wander to homepage/news.
    if not scope_prefixes and not path_scope:
        start_path = urlparse(start_url).path.rstrip("/")
        if start_path and start_path != "/":
            scope_prefixes = (start_path,)

    exclude_patterns = _as_prefixes(exclude_paths)

    base_domain = urlparse(start_url).netloc
    visited: set[str] = set()
    queue: deque[str] = deque()
    result: list[str] = []

    start_norm = normalize_url(start_url)
    visited.add(start_norm)
    queue.append(start_url)

    while queue and (max_pages is None or len(result) < max_pages):
        if cancel_check and cancel_check():
            logger.info("BFS crawl cancelled by user")
            break
        current = queue.popleft()
        if _is_excluded(urlparse(current).path, exclude_patterns):
            continue
        if page_allowed is None or page_allowed(current):
            result.append(current)

        if progress_callback:
            progress_callback({
                "phase": "discovered",
                "url": current,
                "count": len(visited),
                "message": f"Crawling frontier: {current}",
            })

        try:
            resp = session.get(current, timeout=timeout)
            if resp.status_code != 200:
                continue
            html = decode_response(resp)
        except Exception:
            continue

        # Extract links
        try:
            if hasattr(provider, "extract_links"):
                links = provider.extract_links(
                    current,
                    html,
                    path_scope=path_scope if not scope_prefixes else None,
                    exclude_paths=list(exclude_patterns) or None,
                )
                if scope_prefixes:
                    # Provider call got no scope — enforce segment-boundary here.
                    links = {
                        u for u in links
                        if _within_scope(urlparse(u).path, scope_prefixes)
                        and not _is_excluded(urlparse(u).path, exclude_patterns)
                    }
            else:
                soup = BeautifulSoup(html, "html.parser")
                links = set()
                current_norm = normalize_url(current)
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    if href.startswith(("javascript:", "mailto:", "tel:", "data:")):
                        continue
                    full = urljoin(current, href)
                    parsed = urlparse(full)
                    if parsed.netloc != base_domain:
                        continue
                    if is_md_url(full):
                        continue
                    if parsed.path.startswith("/~gitbook"):
                        continue
                    # Strip fragments; drop pure-anchor self-links.
                    stripped = urlunparse(
                        (parsed.scheme, parsed.netloc, parsed.path, "", parsed.query, "")
                    )
                    if parsed.fragment and normalize_url(stripped) == current_norm:
                        continue
                    if not _within_scope(parsed.path, scope_prefixes):
                        continue
                    if _is_excluded(parsed.path, exclude_patterns):
                        continue
                    links.add(stripped)
        except Exception:
            continue

        for link in sorted(links):
            if not same_domain(link, start_url) or (page_allowed is not None and not page_allowed(link)):
                continue
            norm = normalize_url(link)
            if norm not in visited:
                visited.add(norm)
                queue.append(link)
                if progress_callback and len(visited) % 5 == 0:
                    progress_callback({
                        "phase": "discovered",
                        "url": link,
                        "count": len(visited),
                        "message": f"Discovered URL #{len(visited)}: {link}",
                    })

    return result


def stream_download(
    url: str,
    max_pages: int | None = 0,
    workers: int = CAPTURE_DEFAULTS["workers"],
    session: Optional[requests.Session] = None,
    provider: Optional[Provider] = None,
    progress_callback: Optional[callable] = None,
    path_scope: str | tuple[str, ...] | list[str] | None = None,
    exclude_paths: str | tuple[str, ...] | list[str] | None = None,
    timeout: float = 20.0,
    cancel_check: Optional[callable] = None,
    render: bool = False,
    min_content_chars: int = CAPTURE_DEFAULTS["min_content_chars"],
    incremental: bool | None = None,
    collect_validators: bool = False,
    previous_pages: tuple[str, ...] = (),
    library_base=None,
) -> dict:
    """Download an entire documentation site.

    Auto-detects the documentation platform, discovers all pages,
    downloads them in parallel, extracts clean markdown, and saves
    to the per-domain storage.

    Args:
        url: Root URL of the documentation site.
        max_pages: Maximum pages to download (``None`` or ``0`` = unlimited).
        workers: Number of concurrent download threads.
        session: Pre-configured requests Session (created if None).
        provider: Provider instance for the site (auto-detected if None).
        progress_callback: Optional callable receiving progress dicts.
        path_scope: URL path prefix(es) to restrict the crawl to.
        exclude_paths: Path substrings to skip even inside the scope.
        timeout: Per-request timeout in seconds.
        cancel_check: Optional callable returning True when cancellation is requested.

    Returns:
        Combined markdown content of all downloaded pages.
    """
    owned_session: _ThreadLocalSession | None = None
    if session is None:
        owned_session = _ThreadLocalSession(
            lambda: _build_pooled_session(timeout, workers)
        )
        session = owned_session

    try:
        session = guarded_session(url, session, cancel_check=cancel_check)
        session.check(url)
        return _stream_download_with_session(
            url=url,
            max_pages=max_pages,
            workers=workers,
            session=session,
            provider=provider,
            progress_callback=progress_callback,
            path_scope=path_scope,
            exclude_paths=exclude_paths,
            timeout=timeout,
            cancel_check=cancel_check,
            render=render,
            min_content_chars=min_content_chars,
            incremental=incremental,
            collect_validators=collect_validators,
            previous_pages=previous_pages,
            library_base=library_base,
        )
    except CrawlPolicyError as exc:
        if cancel_check and cancel_check():
            raise RuntimeError("Capture aborted by user") from exc
        reason = str(exc)
        if progress_callback:
            progress_callback({"phase": "error", "url": url, "error": reason})
            progress_callback({"phase": "done", "pages": 0, "errors": 1, "error": reason,
                               "provider": getattr(provider, "name", "generic")})
        return {"pages": [], "provider": getattr(provider, "name", "generic"),
                "error": reason, "discovered": 1, "failed": 1, "failed_urls": [(url, reason)]}
    finally:
        if owned_session is not None:
            owned_session.close_all()


def _stream_download_with_session(
    *,
    url: str,
    max_pages: int | None,
    workers: int,
    session,
    provider: Optional[Provider],
    progress_callback: Optional[callable],
    path_scope: str | tuple[str, ...] | list[str] | None,
    exclude_paths: str | tuple[str, ...] | list[str] | None,
    timeout: float,
    cancel_check: Optional[callable],
    render: bool,
    min_content_chars: int,
    incremental: bool | None,
    collect_validators: bool,
    previous_pages: tuple[str, ...],
    library_base,
) -> dict:

    domain = canonical_domain(url)

    scope_prefixes = _as_prefixes(path_scope)
    exclude_patterns = _as_prefixes(exclude_paths)

    # Auto-detect provider
    if provider is None:
        provider = detect_provider(url, session)

    logger.info("Detected provider: %s for %s", provider.name, url)

    if progress_callback:
        progress_callback({"phase": "discovery", "status": "start", "url": url})

    # ── Discovery and scope ───────────────────────────────────────
    input_path = urlparse(url).path.rstrip("/")
    implicit_scope = input_path
    doc_roots = {
        "docs", "doc", "documentation", "guide", "guides", "manual",
        "handbook", "tutorial", "tutorials", "learn", "api", "reference",
        "help", "wiki", "kb", "knowledge", "knowledge-base",
    }
    parts = [p for p in input_path.split("/") if p]
    doc_index = next((i for i, part in enumerate(parts) if part.lower() in doc_roots), None)
    single_article = False
    if not scope_prefixes and input_path:
        if doc_index is not None:
            implicit_scope = "/" + "/".join(parts[:doc_index + 1])
        elif provider.name == "generic":
            # An article is a complete document, not an instruction to crawl
            # every unrelated article on the publisher's site.
            try:
                from bs4 import BeautifulSoup
                seed_response = session.get(url, timeout=timeout)
                if seed_response.status_code == 200:
                    soup = BeautifulSoup(decode_response(seed_response), "html.parser")
                    single_article = bool(
                        soup.select_one('meta[property="og:type"][content="article"], '
                                        'meta[property="article:published_time"], '
                                        '[itemtype*="schema.org/Article"], [itemtype*="schema.org/NewsArticle"], '
                                        '[itemtype*="schema.org/BlogPosting"]')
                        or (parts[0].lower() in {"blog", "posts", "news", "articles"}
                            and len(parts) > 1 and soup.find("article"))
                    )
            except Exception:
                pass
            if not single_article and len(parts) > 1:
                implicit_scope = "/" + "/".join(parts[:-1])
        elif len(parts) > 1:
            implicit_scope = "/" + "/".join(parts[:-1])

    effective_scope = scope_prefixes or ((implicit_scope,) if implicit_scope else ())
    root_norm = normalize_url(url)
    previous_norm = {normalize_url(u) for u in previous_pages}
    seed_languages = frozenset(seg for seg in
        (s.replace("_", "-").lower() for s in parts) if seg in _LANG_CODES)

    def allowed(u: str) -> bool:
        parsed = urlparse(u)
        if parsed.scheme not in ("http", "https") or not same_domain(u, url):
            return False
        if single_article and normalize_url(u) != root_norm:
            return False
        path = parsed.path.rstrip("/")
        return (_within_scope(path, effective_scope)
                and not _is_excluded(path, exclude_patterns)
                and not _segment_is_lang(u, exempt_langs=seed_languages))

    discovered_urls: set[str] = set()
    if single_article:
        discovered_urls = {url}
    else:
        try:
            discovered_urls.update(provider.discover_urls(url, session) or ())
        except Exception as exc:
            logger.debug("Provider discovery failed: %s", exc)
        if not discovered_urls:
            for discover in (discover_from_llms_txt, discover_from_sitemap):
                try:
                    discovered_urls.update(discover(url, session) or ())
                except Exception as exc:
                    logger.debug("Discovery failed: %s", exc)

    # A sitemap for the entire host may not list the selected sub-portal.
    # Such an inventory is irrelevant, so crawl links within the selected
    # scope. Conversely, never fall back to an unfiltered inventory when
    # every relevant candidate was excluded by explicit filters.
    def in_selected_scope(u):
        parsed = urlparse(u)
        return (parsed.scheme in ("http", "https") and same_domain(u, url)
                and _within_scope(parsed.path.rstrip("/"), effective_scope)
                and (not single_article or normalize_url(u) == root_norm))
    had_discovery = any(in_selected_scope(u) for u in discovered_urls)
    by_norm = {normalize_url(u): u for u in sorted(discovered_urls) if allowed(u)}
    if had_discovery:
        if not by_norm:
            logger.warning("All discovered URLs were filtered out for %s", url)
            if progress_callback:
                progress_callback({"phase": "warning", "type": "warning", "url": url,
                    "message": "All discovered URLs were filtered out by scope/exclusions; nothing to download."})
        crawl_urls = list(by_norm.values())
    else:
        crawl_urls = _bfs_crawl(url, provider, session,
            max_pages=max_pages if max_pages else None,
            path_scope=effective_scope, exclude_paths=exclude_patterns,
            timeout=timeout, cancel_check=cancel_check,
            progress_callback=progress_callback, page_allowed=allowed)

    # Previously captured in-scope URLs missing from a new inventory are
    # checked, not deleted merely because a sitemap is incomplete.
    if not max_pages and (crawl_urls or not had_discovery):
        known = {normalize_url(u) for u in crawl_urls}
        crawl_urls.extend(u for u in sorted(previous_pages) if allowed(u)
                          and normalize_url(u) not in known)
    # Explicit article input is always represented by its original URL.
    crawl_urls = list(dict.fromkeys(crawl_urls))
    discovered_count = len(crawl_urls)
    if progress_callback:
        progress_callback({"phase": "discovery", "status": "done",
                           "discovered": discovered_count, "url": url})
    logger.info("Discovered %d in-scope URLs for %s", discovered_count, domain)

    if cancel_check and cancel_check():
        raise RuntimeError("Capture aborted by user")

    # Apply max_pages limit (None/0 = unlimited)
    if max_pages:
        crawl_urls = crawl_urls[:max_pages]

    # ── Download ──────────────────────────────────────────────────
    url_content: dict[str, str] = {}
    revalidated_urls: set[str] = set()
    failed_urls: list[tuple[str, str]] = []
    removed_urls: list[str] = []
    root_error: str | None = None
    pending_render: list[tuple[str, str]] = []
    guard = session

    # The facade owns the cache commit after publication. Legacy opt-in
    # low-level captures retain the existing environment switch.
    from .revalidate import ConditionalSession, changed_only_enabled, load_cache, save_cache
    legacy_cache = incremental is None and changed_only_enabled()
    changed_only = (legacy_cache if incremental is None else incremental)
    # Native Markdown may be a different HTTP resource from the HTML URL.
    # Do not attach HTML validators to its extracted body.
    changed_only = bool(changed_only and not render and not provider.PROBE_MD)
    cache_enabled = bool((changed_only or collect_validators) and not render and not provider.PROBE_MD)
    if cache_enabled:
        session = ConditionalSession(session, load_cache(domain, base_dir=library_base) if changed_only else {},
                                     crawl_urls, domain=domain, base_dir=library_base)

    def restricted(resp, html: str) -> str | None:
        status = getattr(resp, "status_code", 200)
        if status in (401, 403, 407, 429, 451):
            return f"Anti-bot / access blocked (HTTP {status})"
        if status == 503:
            return "Service unavailable (HTTP 503)"
        if not html.strip():
            return None
        from bs4 import BeautifulSoup
        import json
        soup = BeautifulSoup(html, "html.parser")
        title = soup.title.get_text(" ", strip=True).lower() if soup.title else ""
        heading = soup.find("h1")
        first_heading = heading.get_text(" ", strip=True).lower() if heading else ""
        # Check structural challenge markers, not arbitrary prose discussing
        # security. Long interstitials cannot pass merely due to their size.
        challenge_titles = ("just a moment", "attention required", "verify you are human",
                            "checking your browser", "access denied", "403 forbidden")
        challenge_ui = soup.select_one(
            '#challenge-form, #challenge-running, #cf-browser-verification, '
            '#cf-challenge-running, form[action*="/cdn-cgi/challenge"], '
            'iframe[src*="captcha-delivery.com"], iframe[src*="challenge-platform"]')
        def exact_title(value, phrases):
            value = re.split(r"\s*[|–—]\s*", value, maxsplit=1)[0].strip(" .!…")
            return value in phrases
        if challenge_ui or exact_title(title, challenge_titles) or exact_title(first_heading, challenge_titles):
            return "Anti-bot challenge / blocked"
        access_titles = ("sign in", "log in", "login required", "subscription required",
                         "subscribe to continue", "members only", "authentication required")
        if any(title.startswith(x) or first_heading.startswith(x) for x in access_titles):
            if soup.select_one('input[type="password"], form, [data-paywall], [class*="paywall"]') or "required" in title or "to continue" in first_heading:
                return "Restricted content / authentication or subscription required"

        def restricted_ld(value):
            if isinstance(value, dict):
                flag = value.get("isAccessibleForFree")
                if flag is False or (isinstance(flag, str) and flag.lower() == "false"):
                    return True
                return any(restricted_ld(v) for v in value.values())
            return isinstance(value, list) and any(restricted_ld(v) for v in value)
        for meta in soup.select('script[type="application/ld+json"]'):
            try:
                if restricted_ld(json.loads(meta.get_text() or meta.string or "")):
                    return "Restricted content / paywall"
            except (ValueError, TypeError):
                pass
        # Some native endpoints return plain text interstitials even with
        # HTTP 200. Match the opening heading, not an ordinary article's body.
        if not soup.find(["html", "body", "article", "main"]):
            first = html.lstrip().splitlines()[0].lstrip("# ").lower()
            if exact_title(first, challenge_titles + access_titles):
                return "Restricted content / challenge response"
        return None

    def valid(content: str) -> bool:
        return bool(content and len(content.strip()) >= min_content_chars)

    def download_one(target: str) -> tuple[str | None, str, str | None, bool, bool]:
        """Return content, URL, error, revalidated, explicitly removed."""
        if cancel_check and cancel_check():
            return None, target, "Cancelled", False, False
        call_session = _SingleCallSession(session, target)
        try:
            resp = call_session.prefetch()
            html = decode_response(resp) if getattr(resp, "status_code", 0) == 200 else ""
            denied = restricted(resp, html)
            if denied:
                return None, target, denied, False, False
            cached = session.revalidated_markdown(target) if changed_only else None
            if cached is not None and valid(cached):
                return cached, target, None, True, False
            content = provider.extract_content(target, call_session)
            # A native .md probe can itself return a 200 interstitial. An
            # explicitly public HTML page may still be extracted, but never
            # accept the restricted probe body or render it.
            for fetched, observed in call_session.responses:
                if fetched != target and getattr(observed, "status_code", 0) == 200:
                    probe_denied = restricted(observed, decode_response(observed))
                    if probe_denied:
                        content = (provider._extract_md_from_html(html) if html and
                                   getattr(resp, "status_code", 0) == 200 else "")
                        break
            if valid(content):
                return content, target, None, False, False
            # A provider-specific extractor can fail on a legitimate page.
            # Reuse the same permitted HTML and require a semantic root for the
            # generic fallback; never treat an entire interstitial/nav as article.
            if html and not looks_like_spa_shell(html) and provider.name != "generic":
                from bs4 import BeautifulSoup
                from .providers.generic import GenericProvider
                soup = BeautifulSoup(html, "html.parser")
                if soup.select_one('main, article, [role="main"]'):
                    fallback = GenericProvider._extract_md_from_html(html)
                    if valid(fallback):
                        return fallback, target, None, False, False
            if getattr(resp, "status_code", 0) in (404, 410) and normalize_url(target) in previous_norm:
                return None, target, f"HTTP {resp.status_code}", False, True
            if getattr(resp, "status_code", 0) != 200:
                return None, target, f"HTTP {getattr(resp, 'status_code', 0)}", False, False
            reason = "Client-rendered SPA shell (try --render)" if looks_like_spa_shell(html) else "Content too short"
            return None, target, guard.reason(target) or reason, False, False
        except Exception as exc:
            return None, target, guard.reason(target) or str(exc)[:200], False, False

    def accept(result, *, defer_render=True):
        nonlocal root_error
        content, target, error, reused, removed = result
        if removed:
            removed_urls.append(target)
            return
        if content:
            url_content[target] = content
            if reused:
                revalidated_urls.add(target)
            if progress_callback:
                progress_callback({"phase": "downloaded", "url": target,
                    "title": provider.extract_title(content, target),
                    "size_kb": round(len(content.encode("utf-8")) / 1024, 1),
                    "provider": provider.name, "revalidated": reused})
            return
        error = error or "No content"
        if defer_render and "SPA shell" in error:
            pending_render.append((target, error))
            return
        failed_urls.append((target, error))
        if normalize_url(target) == root_norm and root_error is None:
            root_error = error
        if progress_callback:
            progress_callback({"phase": "error", "url": target, "error": error})

    if render:
        from .utils.renderer import is_render_available
        if not is_render_available():
            raise RuntimeError('Headless rendering requires Playwright. Install with: pip install "docharvest[render]" && playwright install chromium')

    executor = ThreadPoolExecutor(max_workers=workers)
    try:
        futures = {executor.submit(download_one, target): target for target in crawl_urls}
        for future in as_completed(futures):
            if cancel_check and cancel_check():
                executor.shutdown(wait=False, cancel_futures=True)
                raise RuntimeError("Capture aborted by user")
            result = future.result()
            if render and result[0] and not result[3]:
                # An explicitly requested render still undergoes a static
                # access check first, so it never retries a blocked resource.
                pending_render.append((result[1], "Explicit rendering"))
                url_content[result[1]] = result[0]  # valid fallback
            else:
                accept(result)
    finally:
        executor.shutdown(wait=False, cancel_futures=True)

    if pending_render:
        from .utils.renderer import HeadlessRenderer, is_render_available
        renderer = HeadlessRenderer() if is_render_available() else None
        try:
            for target, error in pending_render:
                if cancel_check and cancel_check():
                    raise RuntimeError("Capture aborted by user")
                fallback = url_content.pop(target, None)
                if renderer is not None:
                    try:
                        html = renderer.render_url(target, request_guard=guard.permit)
                        if restricted(None, html) or looks_like_spa_shell(html):
                            raise CrawlPolicyError("Rendered content is restricted or empty")
                        content = provider._extract_md_from_html(html)
                        if valid(content):
                            accept((content, target, None, False, False), defer_render=False)
                            continue
                    except Exception as exc:
                        error = f"Render failed: {exc}"
                if fallback:
                    accept((fallback, target, None, False, False), defer_render=False)
                else:
                    accept((None, target, error, False, False), defer_render=False)
        finally:
            if renderer is not None:
                renderer.close()

    if cancel_check and cancel_check():
        raise RuntimeError("Capture aborted by user")

    # ── Assemble content ─────────────────────────────────────────
    # Deterministic order: follow crawl_urls order (discovery/BFS order),
    # never thread-completion order, so snapshot diffs stay stable.
    ordered_pages: list[tuple[str, str]] = []
    for u in crawl_urls:
        content = url_content.get(u)
        if content:
            ordered_pages.append((u, content))

    page_dicts: list[dict] = []
    for u, raw_content in ordered_pages:
        rewritten = (
            raw_content
            if u in revalidated_urls
            else rewrite_markdown_links(raw_content, u)
        )
        page_dicts.append(
            {
                "url": u,
                "title": provider.extract_title(raw_content, u),
                "content": rewritten,
            }
        )

    pages_errored = len(failed_urls)
    total_size_kb = sum(len(p["content"].encode("utf-8")) for p in page_dicts) / 1024
    validators = {}
    if cache_enabled:
        # Only successfully extracted pages can contribute validators. The
        # stored Markdown hash (not the response HTML hash) binds the cache
        # to the exact page body that a later 304 can reuse.
        from .output_contract import content_hash
        for page in page_dicts:
            u = page["url"]
            entry = session.cache.get(u)
            if entry:
                validators[u] = {**entry, "content_hash": content_hash(page["content"].rstrip())}
        if legacy_cache:
            save_cache(domain, validators, base_dir=library_base)

    err_msg = None if page_dicts else root_error or (failed_urls[0][1] if failed_urls else "No content downloaded")
    if progress_callback:
        done = {"phase": "done", "pages": len(page_dicts), "errors": pages_errored,
                "total_size_kb": round(total_size_kb, 1), "provider": provider.name,
                "revalidated": len(revalidated_urls)}
        if err_msg:
            done["error"] = err_msg
        progress_callback(done)
    if err_msg:
        logger.warning("Download produced 0 pages for %s: %s", url, err_msg)

    return {"pages": page_dicts, "provider": provider.name,
            "discovered": discovered_count, "failed": pages_errored,
            "failed_urls": sorted(failed_urls), "removed_urls": sorted(removed_urls),
            "revalidated": len(revalidated_urls), "validator_updates": validators,
            "limited": bool(max_pages and (discovered_count > max_pages or
                                           (not had_discovery and len(crawl_urls) >= max_pages))),
            **({"error": err_msg} if err_msg else {})}


def download_urls(
    urls: set[str],
    provider: Provider,
    session: requests.Session,
    workers: int = CAPTURE_DEFAULTS["workers"],
    progress_callback: Optional[callable] = None,
) -> dict[str, str]:
    """Download multiple URLs in parallel using the given provider.

    Args:
        urls: Set of URLs to download.
        provider: Provider instance for content extraction.
        session: requests.Session to use.
        workers: Number of concurrent download threads.
        progress_callback: Optional progress callback.

    Returns:
        Dict mapping URL → markdown content for successful downloads.
    """
    results: dict[str, str] = {}
    error_count = 0
    lock = threading.Lock()

    def download_one(url_to_fetch: str) -> tuple[Optional[str], str]:
        try:
            content = provider.extract_content(url_to_fetch, session)
            if content and len(content.strip()) >= 60:
                return content, url_to_fetch
            return None, url_to_fetch
        except Exception:
            return None, url_to_fetch

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(download_one, u): u for u in urls}
        for future in as_completed(futures):
            content, fetched_url = future.result()
            if content:
                results[fetched_url] = content
                if progress_callback:
                    progress_callback({
                        "phase": "downloaded",
                        "url": fetched_url,
                        "size_kb": round(len(content.encode("utf-8")) / 1024, 1),
                    })
            else:
                with lock:
                    error_count += 1
                if progress_callback:
                    progress_callback({
                        "phase": "error",
                        "url": fetched_url,
                        "error": "Download failed",
                    })

    return results
