import re

from src.models.audit import AuditIssue, MetadataFetchStatus, PageFetchInfo
from src.models.input import StoryPage
from src.services.page_fetcher import PageMetadata

_SCORE_RESTATEMENT = re.compile(r".+ scored \d+/100\.?$", re.IGNORECASE)

def _status_for_page(page_id: str, pages: list[StoryPage], metadata: list[PageMetadata]) -> MetadataFetchStatus:
    for page, meta in zip(pages, metadata, strict=True):
        if page.page_id == page_id:
            return meta.metadata_fetch_status
    return "fallback_unavailable"


def build_fetch_issues(
    pages: list[StoryPage],
    metadata: list[PageMetadata],
) -> list[AuditIssue]:
    issues: list[AuditIssue] = []
    for page, meta in zip(pages, metadata, strict=True):
        if meta.metadata_fetch_status != "fallback_unavailable":
            continue
        issues.append(
            AuditIssue(
                page_id=page.page_id,
                dimension="destination_match",
                severity="critical",
                description=(
                    f"Linked destination for page {page.page_id} is unavailable; "
                    "no live metadata or usable slug."
                ),
                metadata_fetch_status=meta.metadata_fetch_status,
            )
        )
    return issues


def is_score_restatement(issue: AuditIssue) -> bool:
    if issue.page_id is not None:
        return False
    return bool(_SCORE_RESTATEMENT.match(issue.description.strip()))


def is_fallback_slug_warn_card(issue: AuditIssue) -> bool:
    if issue.metadata_fetch_status == "fallback_slug" and issue.severity == "warn":
        return True
    desc = issue.description.lower()
    return "slug inference" in desc and issue.severity == "warn"


def filter_display_issues(issues: list[AuditIssue]) -> list[AuditIssue]:
    return [
        issue
        for issue in issues
        if not is_score_restatement(issue) and not is_fallback_slug_warn_card(issue)
    ]


def merge_issues(
  llm_issues: list[AuditIssue],
  heuristic_issues: list[AuditIssue],
) -> list[AuditIssue]:
    seen: set[tuple] = set()
    merged: list[AuditIssue] = []

    def key(issue: AuditIssue) -> tuple:
        return (issue.page_id, issue.dimension, issue.severity, issue.description[:80])

    for issue in llm_issues + heuristic_issues:
        k = key(issue)
        if k in seen:
            continue
        seen.add(k)
        merged.append(issue)

    severity_order = {"critical": 0, "warn": 1, "info": 2}
    merged.sort(key=lambda i: (severity_order.get(i.severity, 9), i.dimension))
    return filter_display_issues(merged)


def enrich_llm_issues(
    issues: list[AuditIssue],
    pages: list[StoryPage],
    metadata: list[PageMetadata],
) -> list[AuditIssue]:
    enriched: list[AuditIssue] = []
    for issue in issues:
        status = issue.metadata_fetch_status
        if issue.page_id and status is None:
            status = _status_for_page(issue.page_id, pages, metadata)
        enriched.append(issue.model_copy(update={"metadata_fetch_status": status}))
    return enriched


def append_fallback_rationale_note(rationale: str, page_infos: list[PageFetchInfo]) -> str:
    slug_count = sum(1 for p in page_infos if p.metadata_fetch_status == "fallback_slug")
    unavailable_count = sum(
        1 for p in page_infos if p.metadata_fetch_status == "fallback_unavailable"
    )
    fallback_count = slug_count + unavailable_count
    if fallback_count == 0:
        return rationale

    if unavailable_count > 0 and slug_count == 0:
        note = (
            f"Destination analysis for {unavailable_count} page(s) could not use live "
            "page data — metadata unavailable."
        )
    else:
        note = (
            f"Destination analysis for {fallback_count} page(s) based on URL slug inference "
            "— live page data unavailable."
        )

    return f"{rationale.strip()}\n\n{note}" if rationale.strip() else note
