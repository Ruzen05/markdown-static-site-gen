"""YAML frontmatter extractor, slugifier, and Markdown-to-HTML renderer."""

from __future__ import annotations

import math
import re
from datetime import UTC, date, datetime
from pathlib import Path

import markdown
import yaml

from markdown_static_site_gen.models import BlogPost

_SLUG_CLEAN_RE = re.compile(r"[^a-z0-9]+")
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def slugify(text: str) -> str:
    """Convert any post title or tag into a URL-safe lowercase slug."""
    cleaned = _SLUG_CLEAN_RE.sub("-", text.strip().lower()).strip("-")
    return cleaned or "post"


def split_frontmatter(raw_text: str) -> tuple[dict[str, object], str]:
    """Split optional leading `--- ... ---` YAML frontmatter from Markdown body."""
    lines = raw_text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, raw_text

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in {"---", "..."}:
            end_idx = idx
            break

    if end_idx is None:
        return {}, raw_text

    yaml_block = "".join(lines[1:end_idx])
    body = "".join(lines[end_idx + 1 :]).lstrip("\r\n")
    loaded = yaml.safe_load(yaml_block)
    meta = loaded if isinstance(loaded, dict) else {}
    return meta, body


def parse_markdown_post(path: Path, default_author: str = "Ruzen05") -> BlogPost:
    """Parse a `.md` file into a compiled BlogPost with reading time and TOC."""
    raw = path.read_text(encoding="utf-8")
    meta, md_body = split_frontmatter(raw)

    title = str(meta.get("title") or path.stem.replace("-", " ").title())
    slug = slugify(str(meta.get("slug") or path.stem))

    raw_date = meta.get("date")
    if isinstance(raw_date, date) and not isinstance(raw_date, datetime):
        pub_date = raw_date
    elif isinstance(raw_date, datetime):
        pub_date = raw_date.date()
    elif isinstance(raw_date, str):
        pub_date = date.fromisoformat(raw_date.strip())
    else:
        pub_date = datetime.now(UTC).date()

    raw_tags = meta.get("tags") or []
    tags = [slugify(str(t)) for t in raw_tags] if isinstance(raw_tags, list) else []

    md = markdown.Markdown(extensions=["fenced_code", "tables", "toc"])
    html_body = md.convert(md_body)
    toc_html = getattr(md, "toc", "")

    plain_words = _HTML_TAG_RE.sub(" ", html_body).split()
    read_mins = max(1, math.ceil(len(plain_words) / 200))
    summary = str(meta.get("summary") or " ".join(plain_words[:28]))

    return BlogPost(
        slug=slug,
        title=title,
        published_on=pub_date,
        author=str(meta.get("author") or default_author),
        summary=summary,
        tags=tags,
        draft=bool(meta.get("draft", False)),
        reading_minutes=read_mins,
        raw_markdown=md_body,
        html_body=html_body,
        toc_html=toc_html,
    )
