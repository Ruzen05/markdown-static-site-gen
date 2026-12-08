"""Configuration loader for Markdown Static Site Generator."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class SiteConfig(BaseModel):
    """Site title, canonical base URL, default author, and pagination size."""

    site_title: str = "Dev Engineering Notes"
    base_url: str = "https://example.github.io/blog"
    author: str = "Ruzen05"
    posts_per_page: int = Field(default=5, ge=1)

    @classmethod
    def from_env(cls) -> SiteConfig:
        """Load configuration from environment variables."""
        return cls(
            site_title=os.getenv("SSG_SITE_TITLE", "Dev Engineering Notes"),
            base_url=os.getenv("SSG_BASE_URL", "https://example.github.io/blog").rstrip("/"),
            author=os.getenv("SSG_AUTHOR", "Ruzen05"),
            posts_per_page=int(os.getenv("SSG_POSTS_PER_PAGE", "5")),
        )
