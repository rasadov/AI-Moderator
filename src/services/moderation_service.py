from src.models.audit import AuditStatus
from src.models.input import Story, Tenant
from src.repositories.audit_repository import AuditRepository
from src.services.asset_service import AssetService
from src.services.decision_service import DecisionService
from src.services.issues_builder import (
    append_fallback_rationale_note,
    build_fetch_issues,
    merge_issues,
)
from src.services.page_fetcher import PageFetcher
from src.services.scoring_service import ScoringService


class ModerationService:
    def __init__(
        self,
        repo: AuditRepository,
        page_fetcher: PageFetcher,
        asset_service: AssetService,
        scoring_service: ScoringService,
        decision_service: DecisionService,
    ) -> None:
        self._repo = repo
        self._page_fetcher = page_fetcher
        self._asset_service = asset_service
        self._scoring_service = scoring_service
        self._decision_service = decision_service

    def enqueue_tenant(self, tenant: Tenant) -> list[tuple[int, Story, str]]:
        queued: list[tuple[int, Story, str]] = []
        for story in tenant.stories:
            audit_id = self._repo.create(tenant.tenant_id, story.story_id)
            queued.append((audit_id, story, tenant.tenant_name))
        return queued

    async def process_queue(self, items: list[tuple[int, Story, str]]) -> None:
        for audit_id, story, tenant_name in items:
            await self.process_audit(audit_id, story, tenant_name)

    async def process_audit(
        self, audit_id: int, story: Story, tenant_name: str
    ) -> None:
        try:
            self._repo.update_status(audit_id, AuditStatus.PROCESSING)

            page_metadata = await self._page_fetcher.fetch_for_pages(story.pages)
            page_infos = self._page_fetcher.page_fetch_info(story.pages, page_metadata)
            asset_summaries = await self._asset_service.summarize_pages(
                story.pages, tenant_name
            )
            scoring = await self._scoring_service.score(
                story, tenant_name, asset_summaries, page_metadata
            )

            fetch_issues = build_fetch_issues(story.pages, page_metadata)
            all_issues = merge_issues(scoring.issues, fetch_issues)
            rationale = append_fallback_rationale_note(
                scoring.rationale, page_infos
            )

            decision = self._decision_service.decide(scoring.overall_score)
            result = {
                "story_title": story.story_title,
                "tenant_name": tenant_name,
                "dimensions": scoring.dimensions.model_dump(),
                "issues": [i.model_dump() for i in all_issues],
                "pages": [p.model_dump() for p in page_infos],
            }
            self._repo.complete(
                audit_id,
                decision,
                scoring.overall_score,
                result,
                rationale,
            )
        except Exception as exc:
            self._repo.fail(audit_id, str(exc))
