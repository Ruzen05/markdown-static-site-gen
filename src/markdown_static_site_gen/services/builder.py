"""Jinja2 HTML compiler, tag archive generator, RSS 2.0, sitemap.xml, and scaffolder."""

from __future__ import annotations

import json
import math
import shutil
from collections import defaultdict
from datetime import UTC, datetime, time
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

from jinja2 import BaseLoader, Environment

from markdown_static_site_gen.config import SiteConfig
from markdown_static_site_gen.models import BlogPost, BuildSummary
from markdown_static_site_gen.services.parser import parse_markdown_post, slugify

_BASE_CSS = """
:root { color-scheme: dark; }
body { font-family: system-ui, -apple-system, sans-serif; max-width: 820px;
       margin: 2rem auto; padding: 0 1rem; background: #0f172a; color: #e2e8f0; line-height: 1.65; }
a { color: #38bdf8; text-decoration: none; }
a:hover { text-decoration: underline; }
header { border-bottom: 1px solid #334155; padding-bottom: 1rem; margin-bottom: 2rem; }
article.card { background: #1e293b; padding: 1.25rem; border-radius: 10px; margin-bottom: 1rem; }
.meta { font-size: .88rem; color: #94a3b8; }
.tag { display: inline-block; background: #020617; border: 1px solid #334155;
       padding: .15rem .55rem; border-radius: 999px; font-size: .8rem; margin-right: .35rem; }
pre { background: #020617; padding: 1rem; border-radius: 8px; overflow-x: auto; }
code { font-family: ui-monospace, SFMono-Regular, monospace; }
.pager { display: flex; justify-content: space-between; margin-top: 1.5rem; }
footer { border-top: 1px solid #334155; margin-top: 3rem; padding-top: 1rem; color: #94a3b8; }
"""

_INDEX_TPL = """<!doctype html><html><head><meta charset="utf-8">
<title>{{ site.site_title }}</title>
<link rel="alternate" type="application/rss+xml" title="RSS" href="{{ root }}feed.xml">
<link rel="stylesheet" href="{{ root }}style.css"></head><body>
<header><h1><a href="{{ root }}index.html">{{ site.site_title }}</a></h1>
<p class="meta">{{ heading }} · <a href="{{ root }}feed.xml">RSS</a> ·
<a href="{{ root }}sitemap.xml">Sitemap</a></p></header>
<main>
{% for p in posts %}
<article class="card">
  <h2><a href="{{ root }}posts/{{ p.slug }}/index.html">{{ p.title }}</a></h2>
  <p class="meta">{{ p.published_on }} · {{ p.reading_minutes }} min read · by {{ p.author }}</p>
  <p>{{ p.summary }}</p>
  <div>{% for t in p.tags %}
    <a class="tag" href="{{ root }}tags/{{ t }}/index.html">#{{ t }}</a>
  {% endfor %}</div>
</article>
{% endfor %}
<nav class="pager">
  <div>{% if prev_href %}<a href="{{ prev_href }}">← Newer</a>{% endif %}</div>
  <div>Page {{ page }} of {{ total_pages }}</div>
  <div>{% if next_href %}<a href="{{ next_href }}">Older →</a>{% endif %}</div>
</nav>
</main><footer>Built with markdown-static-site-gen</footer></body></html>
"""

_POST_TPL = """<!doctype html><html><head><meta charset="utf-8">
<title>{{ post.title }} | {{ site.site_title }}</title>
<link rel="stylesheet" href="../../style.css"></head><body>
<header><a href="../../index.html">← {{ site.site_title }}</a></header>
<main><article>
<h1>{{ post.title }}</h1>
<p class="meta">
  {{ post.published_on }} · {{ post.reading_minutes }} min read · by {{ post.author }}
</p>
<div>{% for t in post.tags %}
  <a class="tag" href="../../tags/{{ t }}/index.html">#{{ t }}</a>
{% endfor %}</div>
{{ post.html_body | safe }}
</article></main><footer><a href="../../index.html">Back to home</a></footer></body></html>
"""


def build_static_site(
    content_dir: Path,
    output_dir: Path,
    config: SiteConfig | None = None,
    include_drafts: bool = False,
) -> BuildSummary:
    """Compile Markdown files under `content_dir` into a complete HTML blog in `output_dir`."""
    cfg = config or SiteConfig.from_env()
    posts_dir = content_dir / "posts" if (content_dir / "posts").exists() else content_dir

    parsed: list[BlogPost] = []
    drafts_skipped = 0
    for md_file in sorted(posts_dir.rglob("*.md")):
        post = parse_markdown_post(md_file, default_author=cfg.author)
        if post.draft and not include_drafts:
            drafts_skipped += 1
            continue
        parsed.append(post)

    parsed.sort(key=lambda p: p.published_on, reverse=True)

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "style.css").write_text(_BASE_CSS.strip() + "\n", encoding="utf-8")

    # Copy optional static assets
    static_src = content_dir / "static"
    if static_src.exists() and static_src.is_dir():
        shutil.copytree(static_src, output_dir / "static", dirs_exist_ok=True)

    env = Environment(loader=BaseLoader(), autoescape=True)
    idx_tpl = env.from_string(_INDEX_TPL)
    post_tpl = env.from_string(_POST_TPL)

    pages_written = 1  # style.css

    # 1. Individual post HTML files
    for p in parsed:
        post_out = output_dir / "posts" / p.slug / "index.html"
        post_out.parent.mkdir(parents=True, exist_ok=True)
        post_out.write_text(post_tpl.render(site=cfg, post=p), encoding="utf-8")
        pages_written += 1

    # 2. Paginated main index pages
    per_page = max(1, cfg.posts_per_page)
    total_pages = max(1, math.ceil(len(parsed) / per_page))
    for page_num in range(1, total_pages + 1):
        start = (page_num - 1) * per_page
        chunk = parsed[start : start + per_page]
        root = "" if page_num == 1 else "../../"
        prev_href = (
            ""
            if page_num == 1
            else (f"{root}index.html" if page_num == 2 else f"{root}page/{page_num - 1}/index.html")
        )
        next_href = "" if page_num >= total_pages else f"{root}page/{page_num + 1}/index.html"
        target = (
            output_dir / "index.html"
            if page_num == 1
            else output_dir / "page" / str(page_num) / "index.html"
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            idx_tpl.render(
                site=cfg,
                heading="Latest Articles",
                posts=chunk,
                root=root,
                page=page_num,
                total_pages=total_pages,
                prev_href=prev_href,
                next_href=next_href,
            ),
            encoding="utf-8",
        )
        pages_written += 1

    # 3. Tag archive pages
    by_tag: dict[str, list[BlogPost]] = defaultdict(list)
    for p in parsed:
        for t in p.tags:
            by_tag[t].append(p)
    for tag, tag_posts in by_tag.items():
        tag_out = output_dir / "tags" / tag / "index.html"
        tag_out.parent.mkdir(parents=True, exist_ok=True)
        tag_out.write_text(
            idx_tpl.render(
                site=cfg,
                heading=f"Tag: #{tag}",
                posts=tag_posts,
                root="../../",
                page=1,
                total_pages=1,
                prev_href="",
                next_href="",
            ),
            encoding="utf-8",
        )
        pages_written += 1

    # 4. RSS 2.0 feed.xml, sitemap.xml, and search.json
    (output_dir / "feed.xml").write_text(_build_rss(cfg, parsed), encoding="utf-8")
    (output_dir / "sitemap.xml").write_text(_build_sitemap(cfg, parsed), encoding="utf-8")
    search_index = [
        {
            "slug": p.slug,
            "title": p.title,
            "date": p.published_on.isoformat(),
            "tags": p.tags,
            "summary": p.summary,
            "url": f"/posts/{p.slug}/index.html",
        }
        for p in parsed
    ]
    (output_dir / "search.json").write_text(json.dumps(search_index, indent=2), encoding="utf-8")
    pages_written += 3

    return BuildSummary(
        output_dir=str(output_dir),
        posts_published=len(parsed),
        drafts_skipped=drafts_skipped,
        tags_generated=len(by_tag),
        pages_written=pages_written,
    )


def _build_rss(cfg: SiteConfig, posts: list[BlogPost]) -> str:
    items: list[str] = []
    for p in posts[:20]:
        link = f"{cfg.base_url}/posts/{p.slug}/"
        pub_dt = format_datetime(datetime.combine(p.published_on, time(12, 0), tzinfo=UTC))
        items.append(
            "<item>"
            f"<title>{escape(p.title)}</title>"
            f"<link>{escape(link)}</link>"
            f"<guid>{escape(link)}</guid>"
            f"<pubDate>{escape(pub_dt)}</pubDate>"
            f"<description>{escape(p.summary)}</description>"
            "</item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0"><channel>'
        f"<title>{escape(cfg.site_title)}</title>"
        f"<link>{escape(cfg.base_url)}</link>"
        f"<description>{escape(cfg.site_title)} RSS Feed</description>"
        + "".join(items)
        + "</channel></rss>\n"
    )


def _build_sitemap(cfg: SiteConfig, posts: list[BlogPost]) -> str:
    urls = [f"<url><loc>{escape(cfg.base_url)}/</loc></url>"]
    for p in posts:
        urls.append(
            f"<url><loc>{escape(cfg.base_url)}/posts/{escape(p.slug)}/</loc>"
            f"<lastmod>{p.published_on.isoformat()}</lastmod></url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(urls)
        + "</urlset>\n"
    )


def init_sample_blog(target_dir: Path) -> Path:
    """Scaffold a starter blog workspace with 3 Markdown posts (including 1 draft)."""
    posts_dir = target_dir / "posts"
    posts_dir.mkdir(parents=True, exist_ok=True)
    (posts_dir / "2026-12-01-hello-systems.md").write_text(
        "---\n"
        "title: Building HTTP Servers from Raw Sockets\n"
        "date: 2026-12-01\n"
        "tags: [python, networking, systems]\n"
        "summary: Lessons learned writing an HTTP/1.1 keep-alive parser from scratch.\n"
        "---\n\n"
        "## Why Raw Sockets?\n\n"
        "Parsing `\\r\\n\\r\\n` framing manually makes protocol semantics click.\n\n"
        "```python\n"
        "print('HTTP/1.1 200 OK')\n"
        "```\n",
        encoding="utf-8",
    )
    (posts_dir / "2026-12-05-sqlite-tips.md").write_text(
        "---\n"
        "title: Practical SQLite Indexing Patterns\n"
        "date: 2026-12-05\n"
        "tags: [databases, python]\n"
        "summary: Keeping embedded SQLite fast with covering indexes and WAL mode.\n"
        "---\n\n"
        "| Feature | Benefit |\n| --- | --- |\n| WAL | Concurrent readers |\n",
        encoding="utf-8",
    )
    (posts_dir / "2026-12-08-wip-draft.md").write_text(
        "---\n"
        "title: Unpublished Draft Notes\n"
        "date: 2026-12-08\n"
        "tags: [drafts]\n"
        "draft: true\n"
        "---\n\nWork in progress!\n",
        encoding="utf-8",
    )
    return target_dir


def create_new_post(posts_dir: Path, title: str) -> Path:
    """Write a starter `.md` post file with YAML frontmatter."""
    posts_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.now(UTC).date().isoformat()
    slug = slugify(title)
    dest = posts_dir / f"{today}-{slug}.md"
    dest.write_text(
        f"---\ntitle: {title}\ndate: {today}\ntags: [general]\ndraft: false\n---\n\nWrite here.\n",
        encoding="utf-8",
    )
    return dest
