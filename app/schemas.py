from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class LogEntry(BaseModel):
    timestamp: Optional[str] = None
    message: str
    service: Optional[str] = None
    level: Optional[str] = None


class AnalyzeRequest(BaseModel):
    logs: list[LogEntry]
    repo_path: str = Field(default="./sample_target_repo")
    use_llm: bool = Field(default=False)


class StackFrame(BaseModel):
    file: str
    line: int
    function: Optional[str] = None
    language: Optional[str] = None
    raw: Optional[str] = None


class AnalyzeResponse(BaseModel):
    incident_summary: str
    overall_severity: str
    confidence: float
    incident_classes: list[dict[str, Any]]
    confirmed_facts: list[str]
    suspected_root_causes: list[dict[str, Any]]
    primary_failure_points: list[dict[str, Any]]
    error_categories: list[dict[str, Any]]
    impacted_services: list[dict[str, Any]]
    recommended_actions: list[dict[str, Any]]
    repo_context_used: list[dict[str, Any]]
    features: dict[str, Any]
    needs_human_review: bool