"""Shared public-site transport policy for discovery, extraction and preflight.

A capture follows only HTTP(S) URLs on the selected site, checks robots per
origin, and manually validates redirects before requesting the destination.
Public DNS results must all be globally routable. An explicitly seeded local
loopback development site is supported for offline/user-owned fixtures, never
as a redirect from a public seed. DNS checks are defence-in-depth, not an
operating-system egress sandbox (the HTTP client resolves again when connecting).
"""
from __future__ import annotations

import ipaddress
import re
import socket
import threading
import time
import math
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, unquote

import requests
from urllib3.util.retry import Retry

from docharvest import __version__
from docharvest.identity import canonical_domain, normalize_url

USER_AGENT = f"DocHarvest/{__version__}"
DEFAULT_INTERVAL = 0.15
_REDIRECTS = {301, 302, 303, 307, 308}


class CrawlPolicyError(RuntimeError):
    """An access, scope or transport policy prevented a public request."""


@dataclass(frozen=True)
class _Robots:
    rules: tuple[tuple[bool, str], ...] = ()
    delay: float = 0
    denied: str = ""

    def allows(self, url: str) -> bool:
        if self.denied:
            return False
        path = urlsplit(url).path or "/"
        query = urlsplit(url).query
        target = path + ("?" + query if query else "")
        matches = []
        for allow, pattern in self.rules:
            if not pattern:
                continue
            end = pattern.endswith("$")
            pattern = pattern[:-1] if end else pattern
            parts = re.escape(unquote(pattern)).split(r"\*")
            regex = "^" + ".*".join(parts) + ("$" if end else "")
            if re.search(regex, unquote(target)):
                matches.append((len(pattern.replace("*", "")), allow))
        # RFC 9309: most specific rule; allow wins equally specific ties.
        return max(matches, default=(0, True))[1]


def _parse_robots(text: str) -> _Robots:
    groups = []
    agents: list[str] = []
    rules: list[tuple[bool, str]] = []
    delay = 0.0
    has_directives = False
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        name, sep, value = line.partition(":")
        if not sep:
            continue
        name, value = name.strip().lower(), value.strip()
        if name == "user-agent":
            if has_directives:
                groups.append((agents, rules, delay))
                agents, rules, delay, has_directives = [], [], 0.0, False
            agents.append(value.lower())
        elif agents and name in ("allow", "disallow", "crawl-delay"):
            has_directives = True
            if name == "crawl-delay":
                try:
                    parsed_delay = float(value)
                    if math.isfinite(parsed_delay):
                        delay = max(delay, parsed_delay)
                except ValueError:
                    pass
            elif value:
                rules.append((name == "allow", value))
    if agents:
        groups.append((agents, rules, delay))
    relevant = []
    for agents, rules, delay in groups:
        scores = [len(a) for a in agents if a and a != "*" and a in USER_AGENT.lower()]
        score = max(scores, default=0 if "*" in agents else -1)
        if score >= 0:
            relevant.append((score, rules, delay))
    if not relevant:
        return _Robots()
    score = max(row[0] for row in relevant)
    selected = [row for row in relevant if row[0] == score]
    return _Robots(tuple(rule for _, rules, _ in selected for rule in rules),
                   max(row[2] for row in selected))


def _loopback_host(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class GuardedSession:
    def __init__(self, seed: str, session, *, min_interval: float = DEFAULT_INTERVAL,
                 cancel_check=None, resolve_dns: bool | None = None):
        self._session = session
        self._seed = seed
        self._site = canonical_domain(seed)
        self._local = _loopback_host(urlsplit(seed).hostname or "")
        self._interval = 0 if self._local else max(0, min_interval)
        self._cancel_check = cancel_check
        # Test doubles without an actual network adapter do not resolve DNS.
        # Every production requests transport has adapters (including the
        # per-thread Session proxy); injected test transports remain offline.
        self._resolve_dns = isinstance(getattr(session, "adapters", None), dict) if resolve_dns is None else resolve_dns
        self._robots: dict[str, _Robots] = {}
        self._next: dict[str, float] = {}
        self._reasons: dict[str, str] = {}
        self._lock = threading.RLock()
        adapters = getattr(session, "adapters", {})
        retry = getattr(adapters.get("https://"), "max_retries", None) if isinstance(adapters, dict) else None
        # Retry at this policy layer, not inside the adapter: each attempt is
        # independently scoped, DNS-checked and paced. The configured
        # transport budget remains a maximum, capped to avoid retry storms.
        self._retry_attempts = min(3, max(0, int(getattr(retry, "total", 0) or 0)))
        self._rate_limited: set[str] = set()
        self._validate(seed)

    def _validate(self, url: str) -> str:
        try:
            p = urlsplit(url)
            host = p.hostname or ""
            port = p.port or (443 if p.scheme == "https" else 80)
        except ValueError as exc:
            raise CrawlPolicyError("Invalid URL") from exc
        if p.scheme not in ("http", "https") or not host or p.username is not None or p.password is not None:
            raise CrawlPolicyError("Only public HTTP(S) URLs without credentials are supported")
        if canonical_domain(url) != self._site:
            raise CrawlPolicyError("Outside selected site; submit the other URL separately")
        if urlsplit(self._seed).scheme == "https" and p.scheme == "http":
            raise CrawlPolicyError("Insecure HTTPS downgrade is not allowed")
        if _loopback_host(host) and not self._local:
            raise CrawlPolicyError("Public captures cannot access local addresses")
        try:
            literal = ipaddress.ip_address(host)
        except ValueError:
            literal = None
        if literal is not None and not (literal.is_global or (self._local and literal.is_loopback)):
            raise CrawlPolicyError("Non-public destination address is not allowed")
        if self._resolve_dns:
            try:
                addresses = {ipaddress.ip_address(row[4][0].split("%")[0]) for row in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)}
            except (OSError, ValueError) as exc:
                raise CrawlPolicyError("DNS lookup failed") from exc
            if not addresses or any(not (a.is_global or (self._local and a.is_loopback)) for a in addresses):
                raise CrawlPolicyError("DNS resolved to a non-public destination")
        return f"{p.scheme}://{p.netloc}"

    def _wait(self, origin: str, interval: float) -> None:
        with self._lock:
            slot = max(time.monotonic(), self._next.get(origin, 0))
            self._next[origin] = slot + interval
        while slot > time.monotonic():
            if self._cancel_check and self._cancel_check():
                raise CrawlPolicyError("Capture aborted by user")
            time.sleep(min(0.1, max(0, slot - time.monotonic())))
        if self._cancel_check and self._cancel_check():
            raise CrawlPolicyError("Capture aborted by user")

    def _public_get(self, url: str, **kwargs):
        # Every real per-thread requests session is sanitized before use.
        # Suppress .netrc, proxies, configured auth, ambient cookies and
        # unguarded adapter retries; no authenticated capture is supported.
        current = getattr(self._session, "_current", None)
        transport = current() if callable(current) else self._session
        adapters = getattr(transport, "adapters", None)
        if isinstance(adapters, dict):
            if getattr(transport, "auth", None):
                raise CrawlPolicyError("Authenticated captures are not supported")
            transport.trust_env = False
            transport.proxies.clear()
            transport.cookies.clear()
            for key in list(transport.headers):
                if key.lower() in ("authorization", "cookie", "proxy-authorization"):
                    transport.headers.pop(key, None)
            transport.verify = True
            transport.cert = None
            for adapter in adapters.values():
                if hasattr(adapter, "max_retries"):
                    adapter.max_retries = Retry(total=0)
        return transport.get(url, **kwargs)

    def _load_robots(self, origin: str) -> _Robots:
        # One robots lookup per origin, including in concurrent page workers.
        with self._lock:
            if origin in self._robots:
                return self._robots[origin]
            try:
                url = origin + "/robots.txt"
                # Only same-origin robots redirects. No policy recursion.
                for _ in range(6):
                    if self._validate(url) != origin:
                        raise CrawlPolicyError("robots redirect outside origin")
                    self._wait(origin, self._interval)
                    result = self._public_get(url, timeout=10, allow_redirects=False,
                                               headers={"User-Agent": USER_AGENT})
                    if result.status_code not in _REDIRECTS:
                        break
                    location = result.headers.get("Location")
                    if not location:
                        raise CrawlPolicyError("robots redirect without a destination")
                    url = urljoin(url, location)
                else:
                    raise CrawlPolicyError("robots redirect limit reached")
                status = result.status_code
                if status in (404, 410):
                    rules = _Robots()
                elif status == 200:
                    rules = _parse_robots(result.text)
                else:
                    rules = _Robots(denied=f"robots unavailable or denied (HTTP {status})")
            except Exception as exc:
                rules = _Robots(denied=f"robots unavailable: {exc}")
            self._robots[origin] = rules
            return rules

    def check(self, url: str) -> tuple[str, float]:
        origin = self._validate(url)
        with self._lock:
            if origin in self._rate_limited:
                raise CrawlPolicyError("Origin rate limited this capture; retry later")
        rules = self._load_robots(origin)
        if rules.denied or not rules.allows(url):
            raise CrawlPolicyError(rules.denied or "robots.txt disallows this URL")
        return origin, max(self._interval, rules.delay)

    def permit(self, url: str) -> None:
        origin, interval = self.check(url)
        self._wait(origin, interval)
        self._validate(url)

    def reason(self, url: str) -> str | None:
        with self._lock:
            return self._reasons.get(normalize_url(url))

    def get(self, url: str, **kwargs):
        original = url
        try:
            # The crawl client never forwards authentication or a caller's
            # redirect override. It uses a named crawler UA for robots parity.
            kwargs.pop("allow_redirects", None)
            headers = dict(kwargs.pop("headers", {}) or {})
            headers = {k: v for k, v in headers.items() if k.lower() not in ("authorization", "cookie", "proxy-authorization", "user-agent")}
            headers["User-Agent"] = USER_AGENT
            if any(kwargs.pop(key, None) for key in ("auth", "cookies", "proxies", "cert")):
                raise CrawlPolicyError("Authenticated or proxied captures are not supported")
            if kwargs.get("verify") is False:
                raise CrawlPolicyError("TLS verification cannot be disabled")
            for _ in range(6):
                for attempt in range(self._retry_attempts + 1):
                    origin, interval = self.check(url)
                    self._wait(origin, interval)
                    # Revalidate DNS immediately before each request.
                    self._validate(url)
                    try:
                        result = self._public_get(url, headers=headers, allow_redirects=False, **kwargs)
                    except requests.exceptions.SSLError:
                        raise
                    except (requests.Timeout, requests.ConnectionError):
                        if attempt >= self._retry_attempts:
                            raise
                        self._wait(origin, 0.5 * 2 ** attempt)
                        continue
                    if result.status_code == 429:
                        with self._lock:
                            self._rate_limited.add(origin)
                        return result
                    # If the origin asks for Retry-After on a service error,
                    # do not retry it within this run. This also avoids an
                    # unbounded wait.
                    if result.status_code >= 500 and result.headers.get("Retry-After"):
                        with self._lock:
                            self._rate_limited.add(origin)
                        return result
                    if result.status_code not in (500, 502, 504) or attempt >= self._retry_attempts:
                        break
                    # A long interstitial must not be retried blindly.
                    from docharvest.providers.base import looks_like_challenge_or_blocked
                    if looks_like_challenge_or_blocked(result.text, 200):
                        break
                    self._wait(origin, 0.5 * 2 ** attempt)
                if result.status_code not in _REDIRECTS:
                    return result
                location = result.headers.get("Location")
                if not location:
                    raise CrawlPolicyError("Redirect without a destination")
                url = urljoin(url, location)
                # Do not send conditional validators to a different path.
                headers = {k: v for k, v in headers.items() if k.lower() not in ("if-none-match", "if-modified-since")}
            raise CrawlPolicyError("Redirect limit reached")
        except CrawlPolicyError as exc:
            with self._lock:
                self._reasons[normalize_url(original)] = str(exc)
            raise

    def __getattr__(self, name):
        return getattr(self._session, name)


def guarded_session(url: str, session, **kwargs) -> GuardedSession:
    return GuardedSession(url, session, **kwargs)
