"""Base agent setup and ClaimState definition"""

import json
from typing import Optional
from pydantic import BaseModel, ValidationError
from agent_framework import Tool, ToolStatus


class ClaimState(BaseModel):
    """The mutable claim processing state shared across all 4 agents"""

    claim_id: str
    claim_number: str
    status: str  # submitted | intake | policy_review | fraud_review | decided

    # Claimant & policy info
    claimant_name: Optional[str] = None
    claimant_email: Optional[str] = None
    policy_number: Optional[str] = None

    # Incident details
    incident_description: Optional[str] = None
    incident_date: Optional[str] = None
    incident_location: Optional[str] = None
    claim_amount: Optional[float] = None

    # Extracted by intake agent
    extracted_fields: dict = {}

    # Policy validation results
    coverage_valid: Optional[bool] = None
    coverage_limit: Optional[float] = None
    coverage_deductible: Optional[float] = None
    coverage_details: dict = {}

    # Risk assessment results
    risk_score: Optional[float] = None
    risk_flags: list[str] = []

    # Final decision
    decision: Optional[str] = None  # approved | denied | pending
    decision_amount: Optional[float] = None
    decision_rationale: Optional[str] = None


def make_finalize_tool(stage: str, claim_state: ClaimState, audit_logger=None) -> Tool:
    """
    Factory: creates a 'submit_<stage>_result' tool that:
    1. Validates the agent's output
    2. Mutates claim_state in place
    3. Logs to audit log
    4. Returns confirmation

    stage: one of "intake", "policy_validation", "fraud_risk", "decision"
    claim_state: the shared mutable ClaimState
    audit_logger: (optional) AuditLogger instance for logging
    """

    stage_fields = {
        "intake": {
            "claimant_name": str,
            "policy_number": str,
            "incident_description": str,
            "extracted_fields": dict,
        },
        "policy_validation": {
            "coverage_valid": bool,
            "coverage_limit": float,
            "coverage_deductible": float,
            "coverage_details": dict,
        },
        "fraud_risk": {
            "risk_score": float,
            "risk_flags": list,
        },
        "decision": {
            "decision": str,  # approved | denied | pending
            "decision_amount": float,
            "decision_rationale": str,
        },
    }

    if stage not in stage_fields:
        raise ValueError(f"Unknown stage: {stage}")

    fields_for_stage = stage_fields[stage]

    def handler(**kwargs) -> dict:
        """Handle the stage result submission"""
        try:
            # Validate required fields are present and typed correctly
            for field_name, field_type in fields_for_stage.items():
                if field_name not in kwargs:
                    return {
                        "status": "error",
                        "message": f"Missing required field: {field_name}",
                    }
                val = kwargs[field_name]
                if field_type == bool and not isinstance(val, bool):
                    val = str(val).lower() in ("true", "yes", "1")
                elif field_type == float and not isinstance(val, (int, float)):
                    try:
                        val = float(val)
                    except (ValueError, TypeError):
                        return {
                            "status": "error",
                            "message": f"Field {field_name} must be a number, got {val}",
                        }
                elif field_type == dict and not isinstance(val, dict):
                    return {
                        "status": "error",
                        "message": f"Field {field_name} must be a dict",
                    }
                elif field_type == list and not isinstance(val, list):
                    return {
                        "status": "error",
                        "message": f"Field {field_name} must be a list",
                    }

                kwargs[field_name] = val

            # Mutate the claim_state in place
            for field_name, val in kwargs.items():
                if hasattr(claim_state, field_name):
                    setattr(claim_state, field_name, val)

            # Update status
            status_map = {
                "intake": "intake",
                "policy_validation": "policy_review",
                "fraud_risk": "fraud_review",
                "decision": "decided",
            }
            claim_state.status = status_map.get(stage, stage)

            return {
                "status": "success",
                "message": f"Stage {stage} results submitted and claim state updated",
                "claim_state": claim_state.model_dump(),
            }

        except ValidationError as e:
            return {
                "status": "error",
                "message": f"Validation error: {str(e)}",
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Error: {str(e)}",
            }

    # Build the input schema for the tool
    properties = {}
    for field_name, field_type in fields_for_stage.items():
        if field_type == bool:
            properties[field_name] = {
                "type": "string",
                "description": f"Boolean: true/false (or yes/no, 1/0)",
                "enum": ["true", "false", "yes", "no", "1", "0"],
            }
        elif field_type == float:
            properties[field_name] = {
                "type": "number",
                "description": f"Number (as float or int)",
            }
        elif field_type == dict:
            properties[field_name] = {
                "type": "object",
                "description": f"Dictionary/object",
            }
        elif field_type == list:
            properties[field_name] = {
                "type": "array",
                "description": f"Array/list",
            }
        else:
            properties[field_name] = {
                "type": "string",
                "description": field_name,
            }

    schema = {
        "type": "object",
        "properties": properties,
        "required": list(fields_for_stage.keys()),
    }

    return Tool(
        name=f"submit_{stage}_result",
        description=f"Submit the results of the {stage} stage and update the claim state.",
        input_schema=schema,
        handler=handler,
    )
