import asyncio
import re
from urllib.parse import unquote, urlparse

import httpx

from src.models.input import StoryPage


class PageMetadata:
    def __init__(self, url: str, title: str, description: str, source: str) -> None:
        self.url = url
        self.title = title
        self.description = description
        self.source = source

    def to_dict(self) -> dict[str, str]:
        return {
            "url": self.url,
            "title": self.title,
            "description": self.description,
            "source": self.source,
        }


def _slug_hint(url: str) -> str:
    path = urlparse(url).path.strip("/")
    if not path:
        return url
    slug = path.split("/")[-1]
    return unquote(slug).replace("-", " ").replace("_", " ")


def _extract_meta(html: str) -> tuple[str, str]:
    title_match = re.search(r"<title[^>]*>([^<]+)</title>", html, re.I)
    title = title_match.group(1).strip() if title_match else ""

    def og(prop: str) -> str:
        pattern = rf'<meta[^>]+property=["\']og:{prop}["\'][^>]+content=["\']([^"\']+)'
        match = re.search(pattern, html, re.I)
        if match:
            return match.group(1).strip()
        pattern_alt = rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:{prop}["\']'
        match = re.search(pattern_alt, html, re.I)
        return match.group(1).strip() if match else ""

    og_title = og("title")
    og_desc = og("description")

    desc_match = re.search(
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)',
        html,
        re.I,
    )
    meta_desc = desc_match.group(1).strip() if desc_match else ""

    final_title = og_title or title or ""
    final_desc = og_desc or meta_desc or ""
    return final_title, final_desc


class PageFetcher:
    def __init__(self, timeout_sec: float) -> None:
        self._timeout = timeout_sec

    async def fetch_for_pages(self, pages: list[StoryPage]) -> list[PageMetadata]:
        urls = list(dict.fromkeys(p.action.url for p in pages))
        tasks = [self._fetch_one(url) for url in urls]
        return await asyncio.gather(*tasks)

    async def _fetch_one(self, url: str) -> PageMetadata:
        try:
            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=self._timeout,
            ) as client:
                response = await client.get(
                    url,
                    headers={"User-Agent": "AIModerator/0.1"},
                )
                response.raise_for_status()
                title, description = _extract_meta(response.text)
                if title or description:
                    return PageMetadata(url, title, description, "fetched")
        except Exception:
            pass

        hint = _slug_hint(url)
        return PageMetadata(url, hint, hint, "slug_inferred")
