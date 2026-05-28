from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, validator


class RiskLevel(str, Enum):
    LOW      = "Low"
    MEDIUM   = "Medium"
    HIGH     = "High"
    CRITICAL = "Critical"
    UNKNOWN  = "Unknown"


class SensitiveField(BaseModel):
    """A field identified as privacy-sensitive by the LLM or deterministic pre-scanner."""
    field: str = Field(description="Column or attribute name")
    classification: str = Field(description="Direct PII / Quasi-Identifier / PHI / Financial")
    recommended_action: str = Field(description="Specific mitigation technique")
    reason: str = Field(description="Why this field is sensitive")
    confidence_score: int = Field(default=50, ge=0, le=100)
    detected_by: str = Field(default="llm", description="regex | name_heuristic | llm | merged")

    @validator("confidence_score", pre=True, always=True)
    def clamp(cls, v):
        try:
            return max(0, min(100, int(v)))
        except (TypeError, ValueError):
            return 50


class Violation(BaseModel):
    """A regulation violation mapped to a specific regulation and clause."""
    regulation: str = Field(description="e.g. GDPR, HIPAA, CCPA")
    clause: str = Field(description="Article/section number or clause text")
    violation: str = Field(description="How the dataset violates this clause")
    confidence_score: int = Field(default=50, ge=0, le=100)
    fields: List[str] = Field(default_factory=list, description="Affected column names")

    @validator("confidence_score", pre=True, always=True)
    def clamp(cls, v):
        try:
            return max(0, min(100, int(v)))
        except (TypeError, ValueError):
            return 50


class PotentialAttack(BaseModel):
    """A privacy attack that could be carried out against this dataset."""
    name: str = Field(description="e.g. Linkage Attack, Re-identification Attack")
    description: str = Field(description="How the attack could be carried out")
    risk_factors: str = Field(description="What makes this dataset vulnerable")
    affected_fields: List[str] = Field(default_factory=list)


class AuditReport(BaseModel):
    """Top-level compliance report produced by LLMAuditor."""
    summary: str = Field(description="Executive summary of overall risk")
    risk_level: str = Field(description="Critical / High / Medium / Low / Unknown")
    sensitive_fields: List[SensitiveField] = Field(default_factory=list)
    violations: List[Violation] = Field(default_factory=list)
    potential_attacks: List[PotentialAttack] = Field(default_factory=list)
    pre_scan_flags_count: int = Field(
        default=0,
        description="Number of columns flagged by deterministic pre-scanner before LLM"
    )
    methodology_note: str = Field(
        default=(
            "Analysis combines deterministic regex pre-scanning (confidence=100) "
            "with LLM reasoning grounded in retrieved regulatory context. "
            "No hard-coded PII rules — all regulatory mappings are RAG-sourced."
        )
    )