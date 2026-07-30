-- ClaimFlow AI Postgres Schema
-- Run this with: psql -d claimflow -f db_init/schema.sql

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Claims: the root entity
CREATE TABLE claims (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    claim_number        TEXT UNIQUE NOT NULL,
    status              TEXT NOT NULL DEFAULT 'submitted',
                        -- submitted | intake | policy_review | fraud_review | decided
    claimant_name       TEXT,
    claimant_email      TEXT,
    policy_number       TEXT,
    incident_description TEXT,
    incident_date       DATE,
    incident_location   TEXT,
    claim_amount        NUMERIC(12,2),
    coverage_valid      BOOLEAN,
    coverage_limit      NUMERIC(12,2),
    coverage_deductible NUMERIC(12,2),
    coverage_details    JSONB DEFAULT '{}',
    risk_score          NUMERIC(5,2),
    risk_flags          JSONB DEFAULT '[]',
    decision            TEXT,
                        -- approved | denied | pending
    decision_amount     NUMERIC(12,2),
    decision_rationale  TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Claim Documents: uploaded files and extracted data
CREATE TABLE claim_documents (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    claim_id            UUID NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    filename            TEXT NOT NULL,
    document_type       TEXT,
                        -- photo | police_report | receipt | policy | medical | other
    storage_path        TEXT NOT NULL,
    extracted_text      TEXT,
    extracted_fields    JSONB DEFAULT '{}',
    uploaded_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Audit Log: every tool call and agent decision
CREATE TABLE audit_log (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    claim_id            UUID NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    agent_name          TEXT NOT NULL,
                        -- IntakeAgent | PolicyValidationAgent | FraudRiskAgent | DecisionAgent
    turn_number         INTEGER NOT NULL,
    tool_name           TEXT,
    tool_args           JSONB,
    tool_status         TEXT,
                        -- success | error | blocked
    tool_result         JSONB,
    agent_thought       TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Claim State Snapshots: the full state after each stage (for dashboard + resumability)
CREATE TABLE claim_state_snapshots (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    claim_id            UUID NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    stage               TEXT NOT NULL,
                        -- intake | policy_review | fraud_review | decided
    state_json          JSONB NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes for performance
CREATE INDEX idx_claims_status ON claims(status);
CREATE INDEX idx_claims_created_at ON claims(created_at DESC);
CREATE INDEX idx_audit_log_claim_id ON audit_log(claim_id);
CREATE INDEX idx_audit_log_created_at ON audit_log(created_at DESC);
CREATE INDEX idx_claim_documents_claim_id ON claim_documents(claim_id);
CREATE INDEX idx_claim_state_snapshots_claim_id ON claim_state_snapshots(claim_id);

-- Phase 1: RBAC tables (stubbed out, not used in Phase 0)
-- CREATE TABLE users (
--     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
--     email TEXT UNIQUE NOT NULL,
--     role TEXT NOT NULL DEFAULT 'adjuster',  -- adjuster | supervisor | auditor
--     created_at TIMESTAMPTZ NOT NULL DEFAULT now()
-- );

-- Phase 1: CRM integration tables (stubbed out, not used in Phase 0)
-- CREATE TABLE claimant_history (
--     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
--     claimant_email TEXT NOT NULL,
--     prior_claims INT DEFAULT 0,
--     prior_fraud_flags INT DEFAULT 0,
--     customer_lifetime_value NUMERIC(12,2),
--     updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
-- );
