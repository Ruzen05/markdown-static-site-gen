"""Typer + Rich CLI for scaffolding, building, and serving static Markdown blogs."""

from __future__ import annotations

import functools
import http.server
import socketserver
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from markdown_static_site_gen.config import SiteConfig
from markdown_static_site_gen.services.builder import (
    build_static_site,
    create_new_post,
    init_sample_blog,
)

app = typer.Typer(
    name="md-ssg",
    help="Markdown-to-HTML static blog generator with tags, pagination, RSS, and sitemap.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def init(
    target: Annotated[Path, typer.Argument()] = Path("blog_src"),
) -> None:
    """Scaffold a sample Markdown blog source directory."""
    created = init_sample_blog(target)
    console.print(f"[green]Initialized starter blog[/green] at {created}")


@app.command("new-post")
def new_post(
    title: Annotated[str, typer.Argument()],
    posts_dir: Annotated[Path, typer.Option()] = Path("blog_src/posts"),
) -> None:
    """Create a new Markdown article with YAML frontmatter."""
    p = create_new_post(posts_dir, title)
    console.print(f"[green]Created post[/green] {p}")


@app.command()
def build(
    source: Annotated[Path, typer.Argument()] = Path("blog_src"),
    output: Annotated[Path, typer.Option("-o", "--output")] = Path("site_out"),
    posts_per_page: Annotated[int | None, typer.Option()] = None,
    include_drafts: Annotated[bool, typer.Option("--include-drafts")] = False,
) -> None:
    """Compile Markdown posts into static HTML, tag pages, RSS 2.0, & sitemap.xml."""
    cfg = SiteConfig.from_env()
    if posts_per_page is not None:
        cfg = cfg.model_copy(update={"posts_per_page": posts_per_page})
    summary = build_static_site(source, output, config=cfg, include_drafts=include_drafts)
    console.print(
        f"[bold green]Built static blog[/bold green] in {summary.output_dir}: "
        f"{summary.posts_published} posts published ({summary.drafts_skipped} drafts skipped), "
        f"{summary.tags_generated} tags, {summary.pages_written} files written."
    )


@app.command()
def serve(
    directory: Annotated[Path, typer.Argument()] = Path("site_out"),
    port: Annotated[int, typer.Option()] = 8080,
) -> None:
    """Serve a compiled static blog directory locally over HTTP."""
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        console.print(f"[green]Serving {directory} at http://127.0.0.1:{port}[/green]")
        httpd.serve_forever()
