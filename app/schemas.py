"""Pydantic schemas for ClaimFlow API"""

from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID


class ClaimState(BaseModel):
    """The mutable state shared across all 4 agents in a claim processing"""

    claim_id: str
    claim_number: str
    status: Literal["submitted", "intake", "policy_review", "fraud_review", "decided"]

    # Claimant info
    claimant_name: Optional[str] = None
    claimant_email: Optional[str] = None
    policy_number: Optional[str] = None

    # Incident details
    incident_description: Optional[str] = None
    incident_date: Optional[str] = None
    incident_location: Optional[str] = None
    claim_amount: Optional[float] = None

    # Extracted fields from documents
    extracted_fields: dict = Field(default_factory=dict)

    # Policy validation results
    coverage_valid: Optional[bool] = None
    coverage_limit: Optional[float] = None
    coverage_deductible: Optional[float] = None
    coverage_details: dict = Field(default_factory=dict)

    # Risk assessment results
    risk_score: Optional[float] = None
    risk_flags: list[str] = Field(default_factory=list)

    # Final decision
    decision: Optional[Literal["approved", "denied", "pending"]] = None
    decision_amount: Optional[float] = None
    decision_rationale: Optional[str] = None


# API Request/Response Models

class SubmitClaimRequest(BaseModel):
    """Submit a new claim"""

    claimant_name: str
    claimant_email: Optional[str] = None
    policy_number: str
    incident_description: str
    incident_date: Optional[str] = None
    incident_location: Optional[str] = None
    claim_amount: float


class ClaimResponse(BaseModel):
    """Claim response (mirrors DB row)"""

    id: UUID
    claim_number: str
    status: str
    claimant_name: Optional[str]
    claimant_email: Optional[str]
    policy_number: Optional[str]
    incident_description: Optional[str]
    claim_amount: Optional[float]
    coverage_valid: Optional[bool]
    risk_score: Optional[float]
    decision: Optional[str]
    decision_amount: Optional[float]
    decision_rationale: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AuditLogEntry(BaseModel):
    """Single tool call or decision in the audit log"""

    id: UUID
    claim_id: UUID
    agent_name: str
    turn_number: int
    tool_name: Optional[str]
    tool_args: Optional[dict]
    tool_status: Optional[str]
    tool_result: Optional[dict]
    agent_thought: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class HealthResponse(BaseModel):
    """Health check response"""

    status: str
    message: str
    mcp_servers: dict = Field(default_factory=dict)
