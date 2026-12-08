# markdown-static-site-gen

[![CI](https://github.com/Ruzen05/markdown-static-site-gen/actions/workflows/ci.yml/badge.svg)](https://github.com/Ruzen05/markdown-static-site-gen/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

A Markdown-to-HTML static site generator producing responsive dark-mode blogs complete with YAML frontmatter parsing, fenced code & table rendering, reading-time estimation, draft filtering, tag archive pages, pagination, `feed.xml` (RSS 2.0), `sitemap.xml`, and `search.json`.

## Pipeline

```mermaid
flowchart LR
    MD["Markdown Posts (.md + YAML Frontmatter)"] --> Parse["Frontmatter & Markdown Compiler"]
    Parse -- draft: true --> Skip["Skipped unless --include-drafts"]
    Parse --> J2["Jinja2 Static Templates"]
    J2 --> Out["dist/ (index.html, page/N, posts/slug, tags/tag, feed.xml, sitemap.xml, search.json)"]
```

## Quickstart

```bash
uv sync --dev

# Scaffold sample posts and build a complete static blog
uv run md-ssg init my_blog
uv run md-ssg build my_blog -o dist

# Preview compiled HTML locally on http://127.0.0.1:8080
uv run md-ssg serve dist --port 8080
```

## Running Tests

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
```
