"""SQLAlchemy ORM models for ClaimFlow AI"""

from sqlalchemy import Column, String, Numeric, Boolean, ForeignKey, Integer, DateTime, Text, JSON
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()


class Claim(Base):
    """Insurance claim"""

    __tablename__ = "claims"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_number = Column(String, unique=True, nullable=False, index=True)
    status = Column(String, default="submitted", nullable=False)
    # submitted | intake | policy_review | fraud_review | decided

    claimant_name = Column(String)
    claimant_email = Column(String)
    policy_number = Column(String)
    incident_description = Column(Text)
    incident_date = Column(String)
    incident_location = Column(String)
    claim_amount = Column(Numeric(12, 2))

    coverage_valid = Column(Boolean)
    coverage_limit = Column(Numeric(12, 2))
    coverage_deductible = Column(Numeric(12, 2))
    coverage_details = Column(JSONB, default={})

    risk_score = Column(Numeric(5, 2))
    risk_flags = Column(JSONB, default=[])

    decision = Column(String)  # approved | denied | pending
    decision_amount = Column(Numeric(12, 2))
    decision_rationale = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    documents = relationship("ClaimDocument", back_populates="claim", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLogEntry", back_populates="claim", cascade="all, delete-orphan")
    state_snapshots = relationship("ClaimStateSnapshot", back_populates="claim", cascade="all, delete-orphan")


class ClaimDocument(Base):
    """Uploaded document associated with a claim"""

    __tablename__ = "claim_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String, nullable=False)
    document_type = Column(String)  # photo | police_report | receipt | policy | medical | other
    storage_path = Column(String, nullable=False)
    extracted_text = Column(Text)
    extracted_fields = Column(JSONB, default={})
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    claim = relationship("Claim", back_populates="documents")


class AuditLogEntry(Base):
    """Audit log: every tool call and decision"""

    __tablename__ = "audit_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_name = Column(String, nullable=False)
    # IntakeAgent | PolicyValidationAgent | FraudRiskAgent | DecisionAgent
    turn_number = Column(Integer, nullable=False)
    tool_name = Column(String)
    tool_args = Column(JSONB)
    tool_status = Column(String)  # success | error | blocked
    tool_result = Column(JSONB)
    agent_thought = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    claim = relationship("Claim", back_populates="audit_logs")


class ClaimStateSnapshot(Base):
    """Snapshot of ClaimState after each processing stage"""

    __tablename__ = "claim_state_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id", ondelete="CASCADE"), nullable=False, index=True)
    stage = Column(String, nullable=False)
    # intake | policy_review | fraud_review | decided
    state_json = Column(JSONB, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    claim = relationship("Claim", back_populates="state_snapshots")
