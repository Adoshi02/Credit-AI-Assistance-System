"""The three outputs the assistant produces. Claude's responses are checked against these shapes."""
from typing import List, Literal

from pydantic import BaseModel, Field

Confidence = Literal["low", "medium", "high"]
Severity = Literal["low", "medium", "high"]
AlertSeverity = Literal["low", "medium", "high", "critical"]


class Citation(BaseModel):
    page: int = Field(
        description="Page number from the [Page N] markers in the document, or 0 if it has none."
    )
    quote: str = Field(description="A short passage from the source that supports the point.")


class KeyFact(BaseModel):
    fact: str
    citations: List[Citation]


class Risk(BaseModel):
    risk: str
    severity: Severity
    explanation: str
    citations: List[Citation]


class Summary(BaseModel):
    borrower_name: str
    document_type: str = Field(
        description="For example annual report, loan application or bank statement."
    )
    key_facts: List[KeyFact]
    risk_factors: List[Risk]
    confidence: Confidence
    confidence_reason: str


class CreditMemo(BaseModel):
    borrower_name: str
    borrower_overview: str
    financial_analysis: str = Field(
        description="What the calculated ratios and financial trends say about repayment capacity."
    )
    key_risks: List[Risk]
    mitigants: List[str]
    recommendation: Literal[
        "approve", "approve with conditions", "decline", "needs more information"
    ]
    recommendation_rationale: str
    conditions: List[str] = Field(
        description="Conditions or covenants to attach if approved. Empty if none."
    )
    missing_information: List[str]
    confidence: Confidence
    confidence_reason: str


class Alert(BaseModel):
    signal: str
    severity: AlertSeverity
    evidence: str
    citations: List[Citation]
    suggested_action: str


class AlertReport(BaseModel):
    borrower_name: str
    overall_risk_level: AlertSeverity
    alerts: List[Alert]
    confidence: Confidence
    confidence_reason: str
