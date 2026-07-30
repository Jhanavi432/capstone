"""Claims API endpoints"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List
import uuid
import json

from app.db.session import get_db
from app.db.models import Claim, AuditLogEntry
from app.schemas import SubmitClaimRequest, ClaimResponse, AuditLogEntry as AuditLogSchema
from agents.base import ClaimState
from orchestrator.claim_orchestrator import ClaimOrchestrator

router = APIRouter(prefix="/claims", tags=["claims"])

# Global orchestrator (set during app startup)
_orchestrator: ClaimOrchestrator = None


def set_orchestrator(orchestrator: ClaimOrchestrator):
    """Called from app.main during startup"""
    global _orchestrator
    _orchestrator = orchestrator


@router.post("", response_model=ClaimResponse)
async def submit_claim(
    request: SubmitClaimRequest,
    db: Session = Depends(get_db),
):
    """
    Submit a new claim and start processing.
    """
    if not _orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")

    try:
        # Generate claim number
        claim_number = f"CLM-{uuid.uuid4().hex[:6].upper()}"

        # Create claim in database
        claim = Claim(
            claim_number=claim_number,
            claimant_name=request.claimant_name,
            claimant_email=request.claimant_email,
            policy_number=request.policy_number,
            incident_description=request.incident_description,
            incident_date=request.incident_date,
            incident_location=request.incident_location,
            claim_amount=request.claim_amount,
            status="submitted",
        )
        db.add(claim)
        db.commit()
        db.refresh(claim)

        # Build initial claim state
        claim_state = ClaimState(
            claim_id=str(claim.id),
            claim_number=claim_number,
            status="submitted",
            claimant_name=request.claimant_name,
            claimant_email=request.claimant_email,
            policy_number=request.policy_number,
            incident_description=request.incident_description,
            incident_date=request.incident_date,
            incident_location=request.incident_location,
            claim_amount=request.claim_amount,
        )

        # Run through orchestrator (synchronously for Phase 0)
        final_state = _orchestrator.run_claim(claim_state)

        # Update claim with final state
        claim.status = final_state.status
        claim.coverage_valid = final_state.coverage_valid
        claim.coverage_limit = final_state.coverage_limit
        claim.coverage_deductible = final_state.coverage_deductible
        claim.coverage_details = final_state.coverage_details
        claim.risk_score = final_state.risk_score
        claim.risk_flags = final_state.risk_flags
        claim.decision = final_state.decision
        claim.decision_amount = final_state.decision_amount
        claim.decision_rationale = final_state.decision_rationale
        db.commit()
        db.refresh(claim)

        return ClaimResponse.model_validate(claim)

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{claim_id}", response_model=ClaimResponse)
async def get_claim(claim_id: str, db: Session = Depends(get_db)):
    """Retrieve a claim by ID"""
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return ClaimResponse.model_validate(claim)


@router.get("", response_model=List[ClaimResponse])
async def list_claims(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all claims (paginated)"""
    claims = db.query(Claim).offset(skip).limit(limit).all()
    return [ClaimResponse.model_validate(c) for c in claims]


@router.get("/{claim_id}/audit", response_model=List[AuditLogSchema])
async def get_claim_audit(claim_id: str, db: Session = Depends(get_db)):
    """Get audit log entries for a claim"""
    entries = db.query(AuditLogEntry).filter(
        AuditLogEntry.claim_id == claim_id
    ).order_by(AuditLogEntry.created_at).all()
    return [AuditLogSchema.model_validate(e) for e in entries]
