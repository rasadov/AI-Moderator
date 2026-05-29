from pydantic import BaseModel, Field

from src.models.audit import AuditIssue


class DimensionScores(BaseModel):
    title_quality: int = Field(ge=0, le=100)
    cta_coherence: int = Field(ge=0, le=100)
    category_match: int = Field(ge=0, le=100)
    context_alignment: int = Field(ge=0, le=100)
    destination_match: int = Field(ge=0, le=100)


class ScoringResult(BaseModel):
    dimensions: DimensionScores
    overall_score: int = Field(ge=0, le=100)
    rationale: str
    issues: list[AuditIssue] = []
