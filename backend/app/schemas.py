from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class IncidentIn(BaseModel):
    incident_id: str
    source_url: str | None = None
    title: str | None = None
    severity: str | None = None
    status: str | None = None
    assignee: str | None = None
    organization: str | None = None
    incident_type: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    assets: list[str] = Field(default_factory=list)
    users: list[str] = Field(default_factory=list)
    summary: str | None = None
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    custom_fields: dict[str, Any] = Field(default_factory=dict)


class MailTemplateIn(BaseModel):
    name: str
    subject_template: str
    body_template: str
    is_default: bool = False


class DraftRequest(BaseModel):
    incident_id: str
    template_id: int | None = None
    recipients: list[str] = Field(default_factory=list)
    extra_context: dict[str, Any] = Field(default_factory=dict)


class NoteIn(BaseModel):
    author: str | None = None
    note: str


class EnrichmentIn(BaseModel):
    source: str
    data: dict[str, Any] = Field(default_factory=dict)
