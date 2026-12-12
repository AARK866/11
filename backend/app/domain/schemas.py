from __future__ import annotations
from typing import Any, Literal, TypedDict
from pydantic import BaseModel, Field


class SecurityContext(BaseModel):
    user_id: str
    tenant_id: str
    role: str = "admin"
    allowed_regions: list[str] = Field(default_factory=list)
    sales_person_id: str | None = None


class AnalysisInput(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class SemanticRequest(BaseModel):
    metric: str = "revenue"
    dimensions: list[str] = Field(default_factory=list)
    filters: dict[str, Any] = Field(default_factory=dict)
    time_range: str = "current_month"
    comparison: str | None = None
    analysis_type: Literal["simple", "diagnostic"] = "simple"


class AnalysisStep(BaseModel):
    metric: str
    dimension: str | None = None
    comparison: str | None = None
    reason: str


class AnalysisPlan(BaseModel):
    question: str
    steps: list[AnalysisStep]


class ChartSpec(BaseModel):
    chart_type: Literal["bar", "line", "pie", "number"] = "bar"
    title: str
    dimension: str | None = None
    metric: str = "metric_value"


class Insight(BaseModel):
    conclusion: str
    evidence: list[str] = Field(default_factory=list)
    hypotheses: list[str] = Field(default_factory=list)
    confidence: float = 0.8


class AnalysisState(TypedDict, total=False):
    task_id: str
    trace_id: str
    question: str
    security: dict[str, Any]
    semantic: dict[str, Any]
    plan: list[dict[str, Any]]
    current_step: int
    query_results: list[dict[str, Any]]
    findings: list[str]
    chart_specs: list[dict[str, Any]]
    insight: dict[str, Any]
    model_calls: int
    query_count: int
    error: str | None
