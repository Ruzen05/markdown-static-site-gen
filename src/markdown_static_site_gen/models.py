"""Pydantic domain models for blog posts, build reports, and site metadata."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class BlogPost(BaseModel):
    """Parsed Markdown post with frontmatter metadata and compiled HTML body."""

    slug: str
    title: str
    published_on: date
    author: str = "Ruzen05"
    summary: str = ""
    tags: list[str] = Field(default_factory=list)
    draft: bool = False
    reading_minutes: int = 1
    raw_markdown: str = ""
    html_body: str = ""
    toc_html: str = ""


class BuildSummary(BaseModel):
    """Summary returned after compiling a static blog directory."""

    output_dir: str
    posts_published: int
    drafts_skipped: int
    tags_generated: int
    pages_written: int
