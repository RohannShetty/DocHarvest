"""Small deterministic fixtures for real-world content selection regressions."""

from pathlib import Path

import requests

from docharvest.providers import GenericProvider, MkDocsProvider, NextraProvider, VitePressProvider


_FIXTURES = Path(__file__).parent / "fixtures"


def _fixture(name):
    return (_FIXTURES / name).read_text(encoding="utf-8")


class _FixtureSession:
    """Fail if extraction tries to fetch anything except the two fixture URLs."""

    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        status, body, content_type = self.routes[url]
        response = requests.Response()
        response.status_code = status
        response._content = body.encode("utf-8")
        response.encoding = "utf-8"
        response.headers["Content-Type"] = content_type
        return response


def test_vitepress_empty_home_placeholder_does_not_hide_landing_content():
    url = "https://docs.example.com/"
    session = _FixtureSession({
        url + ".md": (404, "Not found", "text/plain"),
        url: (200, _fixture("vitepress_home_empty_content.html"), "text/html"),
    })

    content = VitePressProvider().extract_content(url, session)

    assert "# Documentation landing page" in content
    assert "index public documentation for local use" in content
    assert "NAVIGATION ONLY" not in content
    assert "FOOTER ONLY" not in content
    assert session.calls == [url + ".md", url]


def test_same_selector_checks_other_matches_before_widening():
    html = """
    <body>
      <div class="vp-doc"></div>
      <div class="vp-doc"><h1>Correct documentation</h1>
        <p>Use the settings file to configure a project and reproduce its documented output.</p>
      </div>
      <section>UNRELATED OUTSIDE CONTENT</section>
    </body>
    """
    content = VitePressProvider._extract_md_from_html(html)
    assert "Correct documentation" in content
    assert "UNRELATED OUTSIDE CONTENT" not in content


def test_thin_placeholder_does_not_mask_substantive_semantic_sibling():
    html = """
    <body>
      <div class="vp-doc">Loading…</div>
      <div class="vp-doc"><h1>Actual documentation</h1>
        <p>Use the settings file to configure a project and reproduce its documented output.</p>
      </div>
    </body>
    """
    content = VitePressProvider._extract_md_from_html(html)
    assert "Actual documentation" in content
    assert "Loading" not in content


def test_short_valid_semantic_page_does_not_widen_to_unrelated_body_text():
    html = """
    <body>
      <main><h1>Short page</h1></main>
      <section>This is unrelated surrounding content with enough characters to look like a substantive page.</section>
    </body>
    """
    assert GenericProvider._extract_md_from_html(html) == "# Short page"


def test_nextra_css_variable_utility_class_is_not_navigation():
    url = "https://docs.example.com/docs"
    session = _FixtureSession({
        url + ".md": (404, "Not found", "text/plain"),
        url: (200, _fixture("nextra_utility_nav_class.html"), "text/html"),
    })

    content = NextraProvider().extract_content(url, session)

    assert "# Configuration guide" in content
    assert "repeatable local capture" in content
    for chrome in ("NAVIGATION ONLY", "NAVBAR BLUR ONLY", "BREADCRUMB ONLY",
                   "TABLE OF CONTENTS ONLY", "FOOTER ONLY"):
        assert chrome not in content
    assert session.calls == [url + ".md", url]


def test_fragment_fallback_does_not_restore_stripped_chrome():
    html = "<nav>Navigation only</nav><script>fakeContent()</script><footer>Footer only</footer>"
    assert GenericProvider._extract_md_from_html(html) == ""


def test_explicit_navigation_role_is_not_a_body_fallback():
    html = '<body><div role="navigation">A long menu of links with no documentation whatsoever.</div></body>'
    assert GenericProvider._extract_md_from_html(html) == ""


def test_empty_native_markdown_falls_back_to_public_html():
    url = "https://docs.example.com/page"
    session = _FixtureSession({
        url + ".md": (200, "\n  \t\n", "text/plain"),
        url: (200, "<body><main><h1>HTML guide</h1><p>Public documentation.</p></main></body>", "text/html"),
    })
    content = VitePressProvider().extract_content(url, session)
    assert "HTML guide" in content
    assert session.calls == [url + ".md", url]


def test_nonempty_native_markdown_stays_preferred_even_when_short():
    url = "https://docs.example.com/page"
    session = _FixtureSession({url + ".md": (200, "# Native guide", "text/plain")})
    assert VitePressProvider().extract_content(url, session) == "# Native guide"
    assert session.calls == [url + ".md"]


def test_mkdocs_material_landing_retains_all_semantic_sections():
    content = MkDocsProvider._extract_md_from_html(
        _fixture("mkdocs_material_multi_section.html")
    )
    assert "First documentation section" in content
    assert "Second documentation section" in content
    assert "NAVIGATION ONLY" not in content
    assert "FOOTER ONLY" not in content


def test_mkdocs_normal_article_keeps_priority_over_landing_wrapper():
    html = """
    <body>
      <div class="mdx-parallax"><h1>Unrelated landing banner</h1>
        <p>A long banner that should not override a normal documentation article.</p></div>
      <article class="md-content__inner md-typeset"><h1>Actual guide</h1>
        <p>Use the project configuration to produce a reproducible local document index.</p>
      </article>
    </body>
    """
    content = MkDocsProvider._extract_md_from_html(html)
    assert "Actual guide" in content
    assert "Unrelated landing banner" not in content
