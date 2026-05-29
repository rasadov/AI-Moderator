from src.config import Settings
from src.models.audit import Decision


class DecisionService:
    def __init__(self, settings: Settings) -> None:
        self._auto_publish_min = settings.auto_publish_min
        self._monitor_min = settings.monitor_min
        self._review_min = settings.review_min

    def decide(self, overall_score: int) -> Decision:
        if overall_score >= self._auto_publish_min:
            return Decision.AUTO_PUBLISH
        if overall_score >= self._monitor_min:
            return Decision.MONITOR
        if overall_score >= self._review_min:
            return Decision.HUMAN_REVIEW
        return Decision.BLOCK
