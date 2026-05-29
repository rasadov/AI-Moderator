import asyncio
import json

from google import genai
from google.genai import types

from src.models.audit import AuditIssue
from src.models.input import Story
from src.models.scoring import DimensionScores, ScoringResult
from src.services.issues_builder import enrich_llm_issues, merge_issues
from src.services.page_fetcher import PageMetadata

DIMENSION_WEIGHTS = {
    "title_quality": 0.2,
    "cta_coherence": 0.2,
    "category_match": 0.2,
    "context_alignment": 0.2,
    "destination_match": 0.2,
}

SCORING_PROMPT = """You are a content quality auditor for short-form media stories.

Score the story on each dimension from 0-100 (higher = more trustworthy/consistent).

Dimensions:
- title_quality: Is the title clear, professional, and accurate?
- cta_coherence: Do CTAs match the story theme and page content?
- category_match: Do categories/tags fit the story?
- context_alignment: Do title, assets, and context agree?
- destination_match: Do linked pages (metadata) align with CTAs and story?

Also return an issues array. Each issue:
- page_id: string or null
- dimension: one of the five dimension keys above
- severity: critical | warn | info
- description: short human-readable explanation
- metadata_fetch_status: fetched | fallback_slug | fallback_unavailable | null

Return JSON only with keys: dimensions, rationale, issues.

Story payload:
{payload}
"""


class ScoringService:
    def __init__(self, api_key: str, model: str) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model

    async def score(
        self,
        story: Story,
        tenant_name: str,
        asset_summaries: list[dict[str, str]],
        page_metadata: list[PageMetadata],
    ) -> ScoringResult:
        payload = {
            "tenant_name": tenant_name,
            "story_id": story.story_id,
            "story_title": story.story_title,
            "context": {
                "categories": story.context.categories,
                "tenant": story.context.tenant,
                "publish_date": str(story.context.publish_date),
            },
            "asset_summaries": asset_summaries,
            "destination_pages": [p.to_dict() for p in page_metadata],
            "pages": [
                {
                    "page_id": p.page_id,
                    "type": p.type,
                    "cta": p.action.cta,
                    "url": p.action.url,
                    "metadata_fetch_status": meta.metadata_fetch_status,
                }
                for p, meta in zip(story.pages, page_metadata, strict=True)
            ],
        }
        return await asyncio.to_thread(
            self._score_sync, story, payload, page_metadata
        )

    def _score_sync(
        self,
        story: Story,
        payload: dict,
        page_metadata: list[PageMetadata],
    ) -> ScoringResult:
        prompt = SCORING_PROMPT.format(payload=json.dumps(payload, indent=2))
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
        text = response.text or "{}"
        data = json.loads(text)
        dimensions = DimensionScores(**data["dimensions"])
        overall = self._weighted_overall(dimensions)

        raw_issues = data.get("issues", [])
        llm_issues = enrich_llm_issues(
            [AuditIssue(**item) for item in raw_issues],
            story.pages,
            page_metadata,
        )
        issues = merge_issues(llm_issues, [])

        return ScoringResult(
            dimensions=dimensions,
            overall_score=overall,
            rationale=data.get("rationale", ""),
            issues=issues,
        )

    def _weighted_overall(self, dimensions: DimensionScores) -> int:
        scores = dimensions.model_dump()
        total = sum(scores[k] * DIMENSION_WEIGHTS[k] for k in DIMENSION_WEIGHTS)
        return round(total)
