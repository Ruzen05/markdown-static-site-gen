"""Tests for YAML frontmatter parsing, static site compilation, pagination, RSS, & CLI."""

from __future__ import annotations

import json
from pathlib import Path
from xml.etree import ElementTree

from typer.testing import CliRunner

from markdown_static_site_gen.cli import app as cli_app
from markdown_static_site_gen.config import SiteConfig
from markdown_static_site_gen.services.builder import build_static_site, init_sample_blog


def test_build_static_site_pagination_drafts_tags_rss_and_sitemap(tmp_path: Path) -> None:
    src = init_sample_blog(tmp_path / "src_blog")
    out = tmp_path / "dist"
    cfg = SiteConfig(
        site_title="Test Dev Blog",
        base_url="https://blog.example.test",
        posts_per_page=1,
    )

    summary = build_static_site(src, out, config=cfg, include_drafts=False)
    assert summary.posts_published == 2
    assert summary.drafts_skipped == 1
    assert summary.tags_generated == 4  # python, networking, systems, databases

    # Pagination page 1 & page 2 exist; draft excluded
    index1 = (out / "index.html").read_text(encoding="utf-8")
    index2 = (out / "page" / "2" / "index.html").read_text(encoding="utf-8")
    assert "Practical SQLite Indexing Patterns" in index1
    assert "Building HTTP Servers from Raw Sockets" in index2
    assert "Unpublished Draft Notes" not in index1

    # Tag archive & individual post HTML
    assert (out / "tags" / "python" / "index.html").exists()
    post_html = (out / "posts" / "2026-12-01-hello-systems" / "index.html").read_text(
        encoding="utf-8"
    )
    assert "<code>" in post_html

    # Valid RSS 2.0 XML & sitemap.xml & search.json
    rss_root = ElementTree.fromstring((out / "feed.xml").read_text(encoding="utf-8"))
    assert rss_root.tag == "rss"
    assert len(rss_root.findall("./channel/item")) == 2

    sm_root = ElementTree.fromstring((out / "sitemap.xml").read_text(encoding="utf-8"))
    assert len(list(sm_root)) == 3  # root + 2 posts

    search = json.loads((out / "search.json").read_text(encoding="utf-8"))
    assert len(search) == 2


def test_cli_init_new_post_and_build(tmp_path: Path) -> None:
    runner = CliRunner()
    blog_dir = tmp_path / "cli_blog"
    out_dir = tmp_path / "cli_out"

    assert runner.invoke(cli_app, ["init", str(blog_dir)]).exit_code == 0
    assert (
        runner.invoke(
            cli_app,
            ["new-post", "Third Post", "--posts-dir", str(blog_dir / "posts")],
        ).exit_code
        == 0
    )
    res = runner.invoke(
        cli_app,
        ["build", str(blog_dir), "-o", str(out_dir), "--include-drafts"],
    )
    assert res.exit_code == 0
    assert "4 posts published" in " ".join(res.output.split())
