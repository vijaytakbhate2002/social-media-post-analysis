"""
models.py
---------
Pydantic request and response models for the API.
Keeping models in one place makes schema changes easy to track and test.
"""

from pydantic import BaseModel, HttpUrl, field_validator
from typing import Optional


# ── Request ──────────────────────────────────────────────────────────────────

class AnalysisRequest(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def url_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("URL must not be empty")
        return v.strip()


# ── Sub-models ────────────────────────────────────────────────────────────────

class WordFrequency(BaseModel):
    word: str
    count: int


class SentimentDistribution(BaseModel):
    positive: int
    neutral: int
    negative: int
    positive_pct: float
    neutral_pct: float
    negative_pct: float


class NLPResult(BaseModel):
    wordcloud_image: str          # base64-encoded PNG
    top_words: list[WordFrequency]
    sentiment: SentimentDistribution
    total_tokens_analyzed: int


class LLMResult(BaseModel):
    analysis_markdown: str
    model_used: str


# ── Response ──────────────────────────────────────────────────────────────────

class AnalysisResponse(BaseModel):
    platform: str
    post_title: Optional[str] = None
    comment_count: int
    nlp: NLPResult
    llm: LLMResult


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
