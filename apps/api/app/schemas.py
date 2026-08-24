"""Typed API schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

MODES = ("natural", "professional", "academic", "technical", "casual", "concise", "my_style")


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200_000)


class TransformRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200_000)
    mode: str = "natural"
    style_profile_id: int | None = None
    model: str | None = None
    preserve_numbers: bool = True
    preserve_citations: bool = True
    preserve_quotes: bool = True


class QualityWarning(BaseModel):
    check: str
    detail: str


class QualityReport(BaseModel):
    semantic_similarity: float | None = None
    protected_span_integrity: bool
    numbers_preserved: bool
    citations_preserved: bool
    urls_preserved: bool
    structure_preserved: bool
    readability_before: float | None = None
    readability_after: float | None = None
    warnings: list[QualityWarning] = []


class StyleMatchFeedback(BaseModel):
    aspect: str
    verdict: str


class TransformResponse(BaseModel):
    id: int | None = None
    original: str
    transformed: str
    mode: str
    model: str
    stages: list[str]
    quality: QualityReport
    style_match: list[StyleMatchFeedback] | None = None
    diff: list[dict]


class SystemStatus(BaseModel):
    api: str
    database: str
    inference_runtime: str
    writing_model_installed: bool
    embedding_model_installed: bool
    installed_models: list[str]
    recommended_model: str
    version: str


class StyleProfileOut(BaseModel):
    id: int
    name: str
    sample_count: int
    features: dict
    summary: str


class StyleProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    samples: list[str] = Field(min_length=1, max_length=10)


class HistoryItem(BaseModel):
    id: int
    created_at: str
    mode: str
    model: str
    word_count: int
    preview: str
    warning_count: int
