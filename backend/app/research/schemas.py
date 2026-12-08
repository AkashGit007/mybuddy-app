"""The shape every research result must have before it is stored or shown."""

import re
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

SourceId = Annotated[str, StringConstraints(pattern=r"^s\d{1,3}$")]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)]
SummaryText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
SourceTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]

_URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)

SECTIONS = ("trends", "competitors", "price_bands", "risks")


class Source(BaseModel):
    id: SourceId
    title: SourceTitle
    url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]

    @field_validator("url")
    @classmethod
    def must_be_web_url(cls, value: str) -> str:
        if not _URL_RE.match(value):
            raise ValueError("Source URL must start with http:// or https://")
        return value


class Finding(BaseModel):
    title: ShortText
    detail: LongText
    source_ids: list[SourceId] = Field(min_length=1, max_length=5)


class ResearchFindings(BaseModel):
    summary: SummaryText
    trends: list[Finding] = Field(min_length=1, max_length=8)
    competitors: list[Finding] = Field(default_factory=list, max_length=8)
    price_bands: list[Finding] = Field(default_factory=list, max_length=6)
    risks: list[Finding] = Field(default_factory=list, max_length=8)
    sources: list[Source] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def every_finding_is_cited(self) -> "ResearchFindings":
        ids = [source.id for source in self.sources]
        if len(ids) != len(set(ids)):
            raise ValueError("Source ids must be unique")
        known = set(ids)
        for section in SECTIONS:
            for finding in getattr(self, section):
                unknown = [i for i in finding.source_ids if i not in known]
                if unknown:
                    raise ValueError(f"Finding '{finding.title}' cites unknown source {unknown[0]}")
        return self


class ResearchRunOut(BaseModel):
    id: uuid.UUID
    brand_id: uuid.UUID
    status: Literal["running", "succeeded", "failed"]
    provider_model: str | None
    findings: ResearchFindings | None
    error: str | None
    created_at: datetime
    completed_at: datetime | None
