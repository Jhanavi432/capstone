#!/usr/bin/env python3
"""
H2 Prototype: Insurance Agent with Typed Tools & JSON Schema Validation

Demonstrates two typed tools with strict JSON-Schema validation.
Shows both valid and invalid claim scenarios.

Run: python h2_insurance.py
"""

import json
from agent_framework import Tool, Agent, SimulatedLLM


def get_claim_status(claim_id: str) -> dict:
    """Check insurance claim status."""
    claims = {
        "CLM-3321": {
            "status": "under_review",
            "amount": 5000,
            "submitted_date": "2024-07-15",
            "type": "auto",
        },
        "CLM-1107": {
            "status": "approved",
            "amount": 2500,
            "payout_date": "2024-07-25",
            "type": "home",
        },
    }
    return claims.get(claim_id, {"error": "Claim not found"})


def check_policy_coverage(policy_id: str) -> dict:
    """Check policy coverage limits."""
    return {
        "policy_id": policy_id,
        "coverage_limit": 100000,
        "deductible": 500,
        "active": True,
    }


# Create tools with strict schema validation
tools = [
    Tool(
        name="get_claim_status",
        description="Check the status of an insurance claim",
        input_schema={
            "type": "object",
            "properties": {
                "claim_id": {
                    "type": "string",
                    "description": "Claim ID (must match format CLM-####)",
                    "pattern": r"^CLM-\d+$",
                }
            },
            "required": ["claim_id"],
        },
        handler=get_claim_status,
    ),
    Tool(
        name="check_policy_coverage",
        description="Check policy coverage limits and deductible",
        input_schema={
            "type": "object",
            "properties": {
                "policy_id": {
                    "type": "string",
                    "description": "Policy ID",
                }
            },
            "required": ["policy_id"],
        },
        handler=check_policy_coverage,
    ),
]


def main():
    """Run insurance agent with validation scenarios."""
    print(f"\n{'='*70}")
    print("H2 PROTOTYPE: INSURANCE - TYPED TOOLS & SCHEMA VALIDATION")
    print(f"{'='*70}\n")

    agent = Agent(
        name="Insurance Agent",
        tools=tools,
        system_prompt="You are an insurance agent. Help customers with claims and coverage."
    )

    # Test scenarios
    scenarios = [
        ("Check claim CLM-3321", "Valid claim lookup"),
        ("Check policy coverage for POL-5544", "Policy coverage check"),
    ]

    for user_input, description in scenarios:
        print(f"\n--- Scenario: {description} ---")
        print(f"User: {user_input}\n")

        # Simulate agent reasoning
        llm = SimulatedLLM()
        thought, tool_calls = llm.evaluate(user_input, tools)

        print(f"Agent thought: {thought}")

        # Execute tools with validation
        for call in tool_calls:
            tool_name = call["name"]
            args = call.get("args", {})
            print(f"\nTool Call: {tool_name}({json.dumps(args)})")

            # Validate before executing
            valid, error = agent.tools[tool_name].validate_input(args)
            if not valid:
                print(f"  ❌ Validation Error: {error}")
                continue

            # Execute
            status, result = agent.tools[tool_name].execute(args)
            print(f"  Status: {status.value}")
            print(f"  Result: {json.dumps(result, indent=4)}")

    # Show tool schemas
    print(f"\n\n{'='*70}")
    print("TOOL SCHEMAS")
    print(f"{'='*70}\n")
    for tool in tools:
        print(f"\nTool: {tool.name}")
        print(f"Description: {tool.description}")
        print(f"Input Schema:")
        print(json.dumps(tool.input_schema, indent=2))
        print(f"Timeout: {tool.timeout_seconds}s")
        print(f"Cost: ${tool.cost_usd}")


if __name__ == "__main__":
    main()
