#!/usr/bin/env python3
"""
MCP Server: Database Operations
Provides access to the Postgres database for claim queries and updates.

Run standalone: python mcp_servers/database_server.py
Requires: DATABASE_URL env var pointing to Postgres
"""

import os
import json
from datetime import datetime
from typing import Optional
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
server = FastMCP("database-server", "1.0.0")

# Database setup
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://claimflow:claimflow@localhost:5432/claimflow"
)

try:
    engine = create_engine(DATABASE_URL, echo=False)
    SessionLocal = sessionmaker(bind=engine)
except Exception as e:
    print(f"Warning: Could not connect to database: {e}")
    engine = None
    SessionLocal = None


def get_db_session():
    """Get a database session"""
    if not SessionLocal:
        raise RuntimeError("Database not configured")
    return SessionLocal()


@server.tool()
def create_claim(
    claim_number: str,
    claimant_name: str,
    policy_number: str,
    incident_description: str,
    claim_amount: float,
    claimant_email: Optional[str] = None,
    incident_date: Optional[str] = None,
    incident_location: Optional[str] = None,
) -> dict:
    """
    Create a new claim in the database.
    """
    if not engine:
        return {"status": "error", "message": "Database not available"}

    try:
        db = get_db_session()
        query = text("""
            INSERT INTO claims (
                claim_number, claimant_name, policy_number,
                incident_description, claim_amount, claimant_email,
                incident_date, incident_location, status
            ) VALUES (
                :claim_number, :claimant_name, :policy_number,
                :incident_description, :claim_amount, :claimant_email,
                :incident_date, :incident_location, 'submitted'
            ) RETURNING id
        """)
        result = db.execute(
            query,
            {
                "claim_number": claim_number,
                "claimant_name": claimant_name,
                "policy_number": policy_number,
                "incident_description": incident_description,
                "claim_amount": claim_amount,
                "claimant_email": claimant_email,
                "incident_date": incident_date,
                "incident_location": incident_location,
            },
        )
        db.commit()
        claim_id = result.scalar()
        db.close()

        return {
            "status": "success",
            "claim_id": str(claim_id),
            "claim_number": claim_number,
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@server.tool()
def get_claim(claim_id: str) -> dict:
    """
    Retrieve a claim by ID.
    """
    if not engine:
        return {"status": "error", "message": "Database not available"}

    try:
        db = get_db_session()
        query = text("""
            SELECT id, claim_number, status, claimant_name, policy_number,
                   incident_description, claim_amount, coverage_valid,
                   risk_score, decision, decision_amount, decision_rationale,
                   created_at, updated_at
            FROM claims WHERE id = :claim_id
        """)
        result = db.execute(query, {"claim_id": claim_id}).fetchone()
        db.close()

        if not result:
            return {"status": "error", "message": f"Claim {claim_id} not found"}

        return {
            "status": "success",
            "claim": {
                "id": str(result[0]),
                "claim_number": result[1],
                "status": result[2],
                "claimant_name": result[3],
                "policy_number": result[4],
                "incident_description": result[5],
                "claim_amount": float(result[6]) if result[6] else None,
                "coverage_valid": result[7],
                "risk_score": float(result[8]) if result[8] else None,
                "decision": result[9],
                "decision_amount": float(result[10]) if result[10] else None,
                "decision_rationale": result[11],
                "created_at": result[12].isoformat() if result[12] else None,
                "updated_at": result[13].isoformat() if result[13] else None,
            },
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@server.tool()
def update_claim_status(claim_id: str, status: str) -> dict:
    """
    Update the status of a claim.
    """
    if not engine:
        return {"status": "error", "message": "Database not available"}

    valid_statuses = ["submitted", "intake", "policy_review", "fraud_review", "decided"]
    if status not in valid_statuses:
        return {
            "status": "error",
            "message": f"Invalid status. Must be one of: {', '.join(valid_statuses)}",
        }

    try:
        db = get_db_session()
        query = text("""
            UPDATE claims SET status = :status, updated_at = NOW()
            WHERE id = :claim_id
            RETURNING id
        """)
        result = db.execute(query, {"status": status, "claim_id": claim_id})
        db.commit()

        if result.rowcount == 0:
            db.close()
            return {"status": "error", "message": f"Claim {claim_id} not found"}

        db.close()
        return {"status": "success", "claim_id": claim_id, "new_status": status}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@server.tool()
def list_claims(limit: int = 50, offset: int = 0) -> dict:
    """
    List all claims (paginated).
    """
    if not engine:
        return {"status": "error", "message": "Database not available"}

    try:
        db = get_db_session()
        query = text("""
            SELECT id, claim_number, status, claimant_name,
                   claim_amount, decision, created_at
            FROM claims
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """)
        results = db.execute(
            query, {"limit": limit, "offset": offset}
        ).fetchall()
        db.close()

        claims = [
            {
                "id": str(r[0]),
                "claim_number": r[1],
                "status": r[2],
                "claimant_name": r[3],
                "claim_amount": float(r[4]) if r[4] else None,
                "decision": r[5],
                "created_at": r[6].isoformat() if r[6] else None,
            }
            for r in results
        ]

        return {
            "status": "success",
            "claims": claims,
            "count": len(claims),
            "limit": limit,
            "offset": offset,
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@server.tool()
def insert_audit_log(
    claim_id: str,
    agent_name: str,
    turn_number: int,
    tool_name: Optional[str] = None,
    tool_args: Optional[dict] = None,
    tool_status: Optional[str] = None,
    tool_result: Optional[dict] = None,
    agent_thought: Optional[str] = None,
) -> dict:
    """
    Insert an entry into the audit log.
    """
    if not engine:
        return {"status": "error", "message": "Database not available"}

    try:
        db = get_db_session()
        query = text("""
            INSERT INTO audit_log (
                claim_id, agent_name, turn_number,
                tool_name, tool_args, tool_status,
                tool_result, agent_thought
            ) VALUES (
                :claim_id, :agent_name, :turn_number,
                :tool_name, :tool_args, :tool_status,
                :tool_result, :agent_thought
            ) RETURNING id
        """)
        result = db.execute(
            query,
            {
                "claim_id": claim_id,
                "agent_name": agent_name,
                "turn_number": turn_number,
                "tool_name": tool_name,
                "tool_args": json.dumps(tool_args) if tool_args else None,
                "tool_status": tool_status,
                "tool_result": json.dumps(tool_result) if tool_result else None,
                "agent_thought": agent_thought,
            },
        )
        db.commit()
        log_id = result.scalar()
        db.close()

        return {
            "status": "success",
            "audit_log_id": str(log_id),
            "claim_id": claim_id,
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    server.run()
