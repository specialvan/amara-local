"""Validation report models for T10."""

from pydantic import BaseModel, Field


class ValidationIssueModel(BaseModel):
    issue_id: str
    category: str
    severity: str
    description: str
    suggestion: str


class ValidationSummaryModel(BaseModel):
    issue_count: int
    high_severity_count: int


class ValidationReportModel(BaseModel):
    schema_version: str
    trace_id: str
    summary: ValidationSummaryModel
    issues: list[ValidationIssueModel] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)

