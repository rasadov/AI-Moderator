import asyncio
import json

from google import genai
from google.genai import types

from src.models.input import StoryPage


class AssetService:
    def __init__(self, api_key: str, model: str) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model

    async def summarize_pages(
        self, pages: list[StoryPage], tenant_name: str
    ) -> list[dict[str, str]]:
        tasks = [self._summarize_page(page, tenant_name) for page in pages]
        return await asyncio.gather(*tasks)

    async def _summarize_page(self, page: StoryPage, tenant_name: str) -> dict[str, str]:
        if page.type == "image":
            summary = await asyncio.to_thread(
                self._summarize_image, page, tenant_name
            )
        else:
            summary = await asyncio.to_thread(
                self._summarize_video_metadata, page, tenant_name
            )
        return {
            "page_id": page.page_id,
            "type": page.type,
            "asset_url": page.asset_url,
            "cta": page.action.cta,
            "summary": summary,
        }

    def _summarize_image(self, page: StoryPage, tenant_name: str) -> str:
        prompt = (
            f"Tenant: {tenant_name}. Page CTA: {page.action.cta}. "
            "Briefly describe what this image likely shows and whether it fits a "
            "professional sports/media story. 2-3 sentences."
        )
        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=[
                    types.Part.from_uri(
                        file_uri=page.asset_url,
                        mime_type="image/jpeg",
                    ),
                    prompt,
                ],
            )
            return response.text or ""
        except Exception:
            return await_fallback_summary(page, tenant_name)

    def _summarize_video_metadata(self, page: StoryPage, tenant_name: str) -> str:
        prompt = (
            f"Tenant: {tenant_name}. Video page (metadata only, no frames analyzed).\n"
            f"URL: {page.asset_url}\n"
            f"CTA: {page.action.cta}\n"
            "Infer likely video content from URL and CTA in 2-3 sentences."
        )
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
        )
        return response.text or "Video asset; content not analyzed."


def await_fallback_summary(page: StoryPage, tenant_name: str) -> str:
    return (
        f"{page.type} asset for {tenant_name}; CTA '{page.action.cta}'. "
        f"URL: {page.asset_url}"
    )
