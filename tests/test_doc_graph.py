"""Tests for the semantic concept graph built from a harvested page tree.

The page tree is nested (one directory per URL segment). A non-recursive walk
read only the pages sitting at the site root — 18 of 388 for a real corpus —
so ``query_doc_graph`` reported zero matches for documented topics. These
tests pin the recursive walk and the collision-free node ids that make it
safe.
"""

from __future__ import annotations

from pathlib import Path

from docharvest.search.graph import build_graph_from_pages


def _write_page(pages_dir: Path, relpath: str, title: str, body: str) -> None:
    page = pages_dir / relpath
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(f"---\ntitle: \"{title}\"\n---\n\n# {title}\n\n{body}", encoding="utf-8")


class TestGraphPageWalk:
    def test_nested_pages_are_included(self, tmp_path: Path):
        pages = tmp_path / "pages"
        _write_page(pages, "index.md", "Index", "Top level page.")
        _write_page(pages, "developers/design/auth.md", "Auth", "## OAuth Model\n\nToken refresh.")

        graph = build_graph_from_pages("docs.example.com", pages)

        labels = {node.label for node in graph.nodes.values()}
        assert "Auth" in labels, "a page nested under a directory must be indexed"
        assert "OAuth Model" in labels

    def test_duplicate_file_stems_do_not_merge_pages(self, tmp_path: Path):
        """Stems repeat across directories (index.md, release.md …). Ids keyed
        on the bare stem merged unrelated pages into one node, so one page's
        content shadowed the other's."""
        pages = tmp_path / "pages"
        _write_page(pages, "guides/index.md", "Guides Index", "Guides body.")
        _write_page(pages, "api/index.md", "API Index", "API body.")

        graph = build_graph_from_pages("docs.example.com", pages)

        page_nodes = [n for n in graph.nodes.values() if n.node_type == "page"]
        assert len(page_nodes) == 2, "two index.md files must stay two nodes"
        assert {n.label for n in page_nodes} == {"Guides Index", "API Index"}

    def test_link_resolves_to_the_nested_target_page_node(self, tmp_path: Path):
        pages = tmp_path / "pages"
        _write_page(pages, "developers/design/auth.md", "Auth", "See [Install](../setup/install.md).")
        _write_page(pages, "developers/setup/install.md", "Install", "Install steps.")

        graph = build_graph_from_pages("docs.example.com", pages)

        links = [edge for edge in graph.edges if edge.relation == "links_to"]
        assert links, "a relative link to a nested page must be captured"
        assert links[0].target_id in graph.nodes, (
            "the link must resolve to a real node, not a dangling id"
        )
        assert graph.nodes[links[0].target_id].label == "Install"

    def test_missing_page_tree_yields_empty_graph(self, tmp_path: Path):
        graph = build_graph_from_pages("docs.example.com", tmp_path / "nope")

        assert graph.nodes == {}
        assert graph.edges == []


class TestGraphCodeFenceAwareness:
    def test_fenced_hash_lines_do_not_become_heading_nodes(self, tmp_path: Path):
        pages = tmp_path / "pages"
        pages.mkdir(parents=True)
        (pages / "index.md").write_text(
            "---\ntitle: Home\n---\n\n# Home\n\n"
            "```python\n## not a heading\n# also not\n```\n\n"
            "~~~bash\n## tilde not a heading\n~~~\n\n"
            "## Real Heading\n\nBody.\n",
            encoding="utf-8",
        )

        graph = build_graph_from_pages("docs.example.com", pages)

        headings = {
            node.label for node in graph.nodes.values() if node.node_type == "heading"
        }
        assert headings == {"Real Heading"}


class TestGraphCache:
    def test_cache_reuses_until_pages_change(self, tmp_path: Path, monkeypatch):
        import docharvest.search.graph as graphmod

        pages = tmp_path / "pages"
        _write_page(pages, "index.md", "Home", "Body.")

        calls = {"n": 0}
        real = graphmod.build_graph_from_pages

        def counting(domain, pages_dir):
            calls["n"] += 1
            return real(domain, pages_dir)

        monkeypatch.setattr(graphmod, "build_graph_from_pages", counting)

        first = graphmod.load_graph_cached("cache.example.com", pages)
        second = graphmod.load_graph_cached("cache.example.com", pages)
        assert calls["n"] == 1, "an unchanged page tree must not be reparsed"
        assert first is second

        # Adding a page changes the signature and forces exactly one rebuild.
        (pages / "new.md").write_text(
            "---\ntitle: New\n---\n\n# New\n\nBody.\n", encoding="utf-8"
        )
        third = graphmod.load_graph_cached("cache.example.com", pages)
        assert calls["n"] == 2
        assert "New" in {node.label for node in third.nodes.values()}

    def test_cache_evicts_lru_beyond_limit(self, tmp_path: Path):
        import docharvest.search.graph as graphmod

        graphmod._GRAPH_CACHE.clear()
        dirs = []
        for i in range(graphmod._GRAPH_CACHE_MAX + 3):
            pages = tmp_path / f"site_{i}" / "pages"
            _write_page(pages, "index.md", f"Site {i}", "Body.")
            dirs.append((f"site{i}.example.com", pages))

        # Populate first _GRAPH_CACHE_MAX entries
        for domain, pages in dirs[: graphmod._GRAPH_CACHE_MAX]:
            graphmod.load_graph_cached(domain, pages)

        # Touch site_0 so it becomes MRU and site_1 becomes LRU
        graphmod.load_graph_cached(dirs[0][0], dirs[0][1])

        # Add one more entry -> site_1 should be evicted, site_0 retained
        extra_domain, extra_pages = dirs[graphmod._GRAPH_CACHE_MAX]
        graphmod.load_graph_cached(extra_domain, extra_pages)

        assert len(graphmod._GRAPH_CACHE) == graphmod._GRAPH_CACHE_MAX
        cached_domains = {k[0] for k in graphmod._GRAPH_CACHE}
        assert "site0.example.com" in cached_domains
        assert "site1.example.com" not in cached_domains
        assert extra_domain in cached_domains


class TestGraphHardening:
    def test_prose_http_verbs_not_matched_as_endpoints(self, tmp_path: Path):
        pages = tmp_path / "pages"
        _write_page(
            pages,
            "guide.md",
            "Guide",
            "GET started quickly. POST request details. DELETE all files. PATCH notes.\n"
            "Real endpoint: GET /api/v1/users/{id} and POST /\n",
        )

        graph = build_graph_from_pages("docs.example.com", pages)
        endpoints = {n.label for n in graph.nodes.values() if n.node_type == "endpoint"}
        assert endpoints == {"GET /api/v1/users/{id}", "POST /"}

    def test_fenced_endpoints_and_links_ignored(self, tmp_path: Path):
        pages = tmp_path / "pages"
        _write_page(pages, "other.md", "Other", "Target page.")
        _write_page(
            pages,
            "guide.md",
            "Guide",
            "```http\nGET /fenced/endpoint\n[ignored](other.md)\n```\n\n"
            "~~~markdown\nPOST /tilde/endpoint\n[also-ignored](other.md)\n~~~\n",
        )

        graph = build_graph_from_pages("docs.example.com", pages)
        assert [n for n in graph.nodes.values() if n.node_type == "endpoint"] == []
        assert [e for e in graph.edges if e.relation == "links_to"] == []

    def test_add_edge_deduplicates_source_target_relation(self):
        from docharvest.search.graph import DocGraph, GraphEdge

        graph = DocGraph("docs.example.com")
        edge = GraphEdge(source_id="a", target_id="b", relation="links_to")
        graph.add_edge(edge)
        graph.add_edge(GraphEdge(source_id="a", target_id="b", relation="links_to"))
        graph.add_edge(GraphEdge(source_id="a", target_id="b", relation="contains"))

        assert len(graph.edges) == 2
        assert len(graph._adjacency["a"]) == 2
