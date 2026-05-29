from datetime import datetime

from pydantic import BaseModel


class Action(BaseModel):
    cta: str
    url: str


class Context(BaseModel):
    categories: list[str]
    tenant: str
    publish_date: datetime


class StoryPage(BaseModel):
    page_id: str
    type: str
    asset_url: str
    action: Action


class Story(BaseModel):
    story_id: str
    story_title: str
    pages: list[StoryPage]
    context: Context


class Tenant(BaseModel):
    tenant_id: str
    tenant_name: str
    last_synced_at: datetime
    stories: list[Story]